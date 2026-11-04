"""2群先行/4群完了の独立再検査。入力specはPOST前に固定されたものを渡す。"""
import hashlib,json,math,sys
from datetime import datetime,timedelta
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];sys.path[:0]=[str(H),str(ROOT),str(H.parent/'2026-11-02_pmix-pipeline')]
from staged_episodes_impl import audit as audit_episodes
from source_gate import verify as verify_source
from archive_audit import audit as audit_archive
from kaggle_nb.shared_source import verify_bundle
from kaggle_nb.o1_raw_native_gate import validate_report
ARMS=('Ctrain','Pmix','Pmix-route0','Pmix-route4')
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def timestamp(s):
 t=datetime.fromisoformat(s.replace('Z','+00:00'))
 if t.tzinfo is None:raise ValueError('UTC offset required')
 return t

def validate(jobs,bundle,reference,stage,*,api_get,source_job,prior=None):
    if stage not in ('paired','all'):raise ValueError('unknown stage')
    labels=ARMS[:2] if stage=='paired' else ARMS
    if set(jobs)!=set(labels):raise ValueError('wrong stage jobs')
    verify_bundle(Path(bundle),reference);source=reference['archive']['sha256'];manifest=reference['manifest_sha256']
    source_proof=verify_source(source_job['archive'],source_job['spec'],reference,api_get)
    if source_proof['source_archive_sha256']!=source:raise ValueError('source provenance mismatch')
    roots={};archives={};identities=set();native={};intervals={};uuids={}
    for label in labels:
        job=jobs[label];archive=Path(job['archive']).resolve();spec=job['spec'];relative=Path(job['output_relative'])
        if relative.is_absolute() or '..' in relative.parts:raise ValueError('unsafe output')
        output=(archive/relative).resolve()
        if not output.is_relative_to(archive) or not output.is_dir():raise ValueError('missing output')
        ident=(spec['kernel_ref'],spec['version'])
        if ident in identities:raise ValueError('duplicate kernel identity')
        identities.add(ident)
        if spec['source_archive_sha256']!=source or spec['source_manifest_sha256']!=manifest or source_proof['kernel_ref'] not in spec['kernel_inputs']:raise ValueError('source reference/input mismatch')
        archives[label]=audit_archive(archive,spec);roots[label]=output
        # api_get must perform a fresh, authenticated pull/status; a saved JSON is insufficient.
        live=api_get(spec['kernel_ref']);m=live['metadata'];status=live['status']
        if (status!='complete' or m['ref']!=spec['kernel_ref'] or m['currentVersionNumber']!=spec['version']
            or m['isPrivate'] is not True or m['enableGpu'] is not True or m['enableTpu'] is not False
            or m['dockerImage']!=spec['docker_image'] or set(m['kernelDataSources'])!=set(spec['kernel_inputs'])
            or m['datasetDataSources']!=spec['dataset_inputs'] or m['enableInternet']!=spec['internet']):raise ValueError('live kernel/version/input mismatch')
        report=read(output/'native_verification.json');row=report.get('arms',{}).get(label,{})
        if report.get('status')!='passed' or report.get('mode')!='smoke' or set(report.get('arms',{}))!={label}:raise ValueError('native report incomplete')
        if row.get('status')!='passed' or row.get('completed_matches')!=4 or type(row.get('optimizer_updates')) is not int or row['optimizer_updates']<32 or row.get('strict_cpu_load') is not True:raise ValueError('native training incomplete')
        weight=(output/row['checkpoint']).resolve()
        if not weight.is_relative_to(output) or not weight.is_file() or sha(weight)!=row['checkpoint_sha256']:raise ValueError('checkpoint mismatch')
        folder=output/'smoke'/label;arm=read(folder/'arm_report.json');clock=read(folder/'clock.json');uuids[label]=arm['gpu_uuid']
        elapsed=arm['elapsed_seconds']
        if type(elapsed) not in (int,float) or not math.isfinite(elapsed) or elapsed<=0 or elapsed>2100:raise ValueError('invalid training elapsed time')
        start=timestamp(clock['release_utc']);intervals[label]=(start,start+timedelta(seconds=elapsed))
        native[label]=row
    eps=audit_episodes(roots,stage)
    for i,label in enumerate(labels):
        if uuids[label]!=eps['gpu_uuids'][i]:raise ValueError('native GPU mismatch')
    for label in ('Ctrain','Pmix'):
        fixed=read(roots[label]/'smoke'/label/'fixed_batch_check.json');validate_report(fixed)
        expected={'original':reference['files']['reference_train.py']['sha256'],'candidate':reference['files']['repo/handyrl/train.py']['sha256']}
        if fixed['source_sha256']!=expected or fixed['gpu_uuid']!=uuids[label]:raise ValueError('fixed batch source/GPU mismatch')
    pairs=[('Ctrain','Pmix')]+([('Pmix-route0','Pmix-route4')] if stage=='all' else [])
    for a,b in pairs:
        if uuids[a]==uuids[b] or max(intervals[a][0],intervals[b][0])>=min(intervals[a][1],intervals[b][1]):raise ValueError('two distinct GPU runs did not overlap')
    inventory={label:archives[label]['inventory_sha256'] for label in labels}
    if stage=='all':
        if not isinstance(prior,dict) or prior.get('status')!='paired_independently_verified' or prior.get('source_archive_sha256')!=source:raise ValueError('paired gate missing')
        if any(prior['inventory_sha256'][a]!=inventory[a] for a in ARMS[:2]):raise ValueError('paired originals changed')
    return {'status':'paired_independently_verified' if stage=='paired' else 'all_routes_independently_verified',
        'source_archive_sha256':source,'source_inventory_sha256':source_proof['inventory_sha256'],'source_kernel_ref':source_proof['kernel_ref'],'inventory_sha256':inventory,'gpu_uuids':uuids,'gpu_model':eps['gpu_model'],
        'selected_kernel_ref_by_role':{label:jobs[label]['spec']['kernel_ref'] for label in labels},'episodes':eps['episodes'],'performance_samples_added':0,'route_may_be_considered':stage=='paired','main_release':False}
