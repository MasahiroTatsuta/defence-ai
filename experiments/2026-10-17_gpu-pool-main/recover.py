"""保存版全出力をGETで回収、JSON/bytes/ASTだけで独立照合。Macで重みをロードしない。"""
import ast
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request
from io_utils import read,save,sha
from control_contract import select_checkpoint,verify_clock
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]

def codes(nb):
    if nb.get('metadata',{}).get('kernelspec')!=dict(display_name='Python 3',language='python',name='python3'):raise ValueError('Python kernelspec missing')
    return [ast.dump(ast.parse(''.join(c['source']))) for c in nb['cells'] if c['cell_type']=='code']

def fetch(slug,archive):
    sys.path.insert(0,str(ROOT/'kaggle_nb'))
    from fetch_kernel import API,get,token,fetch_files
    credential=token();query=urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug=slug))
    pulled=get(API+'/kernels/pull?'+query,credential);status=get(API+'/kernels/status?'+query,credential)
    if status['status'] not in ('complete','error','cancelAcknowledged'):raise ValueError('still running')
    files,log=fetch_files('masahirotatsuta',slug,credential);archive=Path(archive);archive.mkdir(parents=True,exist_ok=True)
    texts={'metadata.json':json.dumps(pulled['metadata'],ensure_ascii=False,sort_keys=True,indent=2)+'\n',
        'status.json':json.dumps(status,sort_keys=True,indent=2)+'\n','notebook.ipynb':pulled['blob']['source'],'kernel-log.json':log or '[]',
        'output-list.json':json.dumps([{k:v for k,v in item.items() if 'url' not in k.lower()} for item in files],sort_keys=True,indent=2)+'\n'}
    for name,value in texts.items():
        path=archive/name
        if path.exists() and path.read_text()!=value:raise ValueError('refuse API snapshot overwrite')
        if not path.exists():path.write_text(value)
    for item in files:
        name=item.get('fileName') or item['fileNameNullable']
        if Path(name).is_absolute() or '..' in Path(name).parts:raise ValueError('unsafe output path')
        path=archive/'files'/name;path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():continue
        temp=path.with_name(path.name+'.downloading')
        with urllib.request.urlopen(item.get('url') or item['urlNullable'],timeout=120) as response,temp.open('wb') as output:
            for block in iter(lambda:response.read(1024*1024),b''):output.write(block)
        temp.replace(path)
    inventory={str(p.relative_to(archive)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in archive.rglob('*') if p.is_file() and p!=archive/'archive_inventory.json'}
    if (archive/'archive_inventory.json').exists() and read(archive/'archive_inventory.json')!=inventory:raise ValueError('recovery changed')
    save(archive/'archive_inventory.json',inventory)

def verify_inventory(root,filename,exclude_nested=False):
    inv=read(root/filename)
    actual={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p!=root/filename and (not exclude_nested or p.name!='inventory.json')}
    if set(inv)!=actual:raise ValueError('missing/extra evidence files')
    for name,item in inv.items():
        p=(root/name).resolve()
        if not p.is_relative_to(root.resolve()) or sha(p)!=item['sha256'] or p.stat().st_size!=item['bytes']:raise ValueError('evidence checksum mismatch: '+name)
    return inv

def verify_api(archive,spec,nb):
    archive=Path(archive);inv=verify_inventory(archive,'archive_inventory.json');meta=read(archive/'metadata.json')
    listed={f.get('fileName') or f['fileNameNullable'] for f in read(archive/'output-list.json')}
    actual={str(p.relative_to(archive/'files')) for p in (archive/'files').rglob('*') if p.is_file()}
    if listed!=actual:raise ValueError('not all API-listed outputs recovered')
    if sum(p.stat().st_size for p in (archive/'files').rglob('*') if p.is_file())>1024**3:raise ValueError('all Notebook outputs exceed one GiB')
    if read(archive/'status.json')['status']!='complete' or meta['currentVersionNumber']!=1 or not meta['isPrivate']:raise ValueError('Notebook incomplete')
    if meta['dockerImage']!=spec['gpu_image'] or meta['machineShape']!='NvidiaTeslaT4' or not meta['enableGpu'] or not meta['enableInternet'] or meta['enableTpu']:raise ValueError('GPU metadata mismatch')
    if set(meta['kernelDataSources'])!=set(spec['kernel_inputs']) or meta['datasetDataSources']!=[spec['dataset']]:raise ValueError('Input refs changed')
    if codes(read(archive/'notebook.ipynb'))!=codes(read(nb)):raise ValueError('actual source changed')
    mode=spec['mode'];roots=list((archive/'files').glob('gpu_pool_'+mode+'_*'))
    if len(roots)!=1:raise ValueError('ambiguous run output')
    root=roots[0];verify_inventory(root,'inventory.json',True)
    if read(root/'campaign.json')!=spec or read(root/'summary.json')['status']!='passed_pending_api_recovery' or read(root/'summary.json')['main_started']!=(mode=='main'):raise ValueError('run campaign/status mismatch')
    binding=read(root/'binding.json')
    if binding!=read(HERE/'binding.json'):raise ValueError('native source binding changed')
    for name,pin in binding['payload_sha256'].items():
        relative=name.removeprefix('repo/handyrl/')
        if name.startswith('repo/handyrl/') and relative in binding['handyrl_original_sha256']:
            if sha(root/name)!=read(root/'patch_manifest.json')[relative]['after']:raise ValueError('patched HandyRL changed')
        elif sha(root/name)!=pin:raise ValueError('payload source changed: '+name)
    env=read(root/'environment.json');result=read(root/(mode+'_verification.json'))
    if env['status']!='passed' or env['finite_tensors']!=315 or result['status']!='passed' or result['mode']!=mode or result['main_started']!=(mode=='main'):raise ValueError('native verification failed')
    if not result['matched_initial_scenarios'] or result['gpu_uuid']!=env['gpu_uuid']:raise ValueError('paired physical scenarios/GPU mismatch')
    if sha(root/'storage_policy.json')!=spec['storage_policy_sha256']:raise ValueError('storage policy changed')
    if sum(p.stat().st_size for p in root.rglob('*') if p.is_file())>1024**3:raise ValueError('output exceeds one GiB')
    from audit_output import source_audit,controls_audit
    source_audit(root,nb);controls=controls_audit(root,spec)
    updates={};matches={}
    for arm in ('A','B'):
        armroot=root/mode/arm;report=read(armroot/'arm_report.json');passed=result['arms'][arm];n=report['completed_matches']
        if n<(16 if mode=='main' else 4) or report['optimizer_updates']<(1000 if mode=='main' else 32) or report['replay']['records']!=4*n or report['replay']['untrainable_records']!=0 or not report['normal_shutdown']:raise ValueError('arm incomplete/replay leak')
        verify_clock(armroot,report,read(armroot/'clock.json'))
        if not all(passed[k] for k in ('strict_cpu_load','all_finite','changed','replay_learner_only')):raise ValueError('CPU reload/weight check failed')
        if sha(root/passed['selected_checkpoint'])!=passed['checkpoint_sha256']:raise ValueError('selected model checksum changed')
        episodes=list((armroot/'episodes').glob('*/episode.json'))
        if len(episodes)!=n or list((armroot/'episodes').glob('*/failure.json')) or list((armroot/'numeric_diagnostics').rglob('failure.json')):raise ValueError('episode failure/missing')
        for episode in episodes:
            item=read(episode)
            if item['status']!='passed' or item['actor_cuda'] or item['actor_torch_threads']!=1:raise ValueError('actor runtime failed')
            retention=read(episode.parent/'retention.json') if (episode.parent/'retention.json').exists() else None
            if retention and (retention['episode_sha256']!=sha(episode) or retention['blocks']!=item['blocks']):raise ValueError('pruning receipt changed')
            for block in item['blocks']:
                path=episode.parent/block['file']
                if path.exists():
                    if sha(path)!=block['sha256'] or path.stat().st_size!=block['bytes']:raise ValueError('raw replay block changed')
                elif not retention or not block.get('audit_passed'):raise ValueError('raw replay block missing without audit receipt')
        if mode=='main':
            selected=select_checkpoint([read(p) for p in (armroot/'training/policies/checkpoints').glob('*.json')],10800,mode)
            cert=read(armroot/'candidate_certificate.json')
            if cert!=read(root/'candidate_pair.json')['arms'][arm] or cert['sha256']!=passed['checkpoint_sha256'] or cert['optimizer_updates']!=selected['optimizer_updates'] or cert['epoch']!=selected['epoch'] or not cert['bound_before_cpu_scores']:raise ValueError('candidate pair/certificate mismatch')
        updates[arm]=report['optimizer_updates'];matches[arm]=n
    return dict(status='api_and_all_files_verified',mode=mode,kernel_ref=meta['ref'],kernel_id=meta['id'],version=1,
        verified_matches=sum(matches.values()),matches_per_arm=matches,optimizer_updates=updates,gpu_uuid=env['gpu_uuid'],performance_samples_added=0,main_started=mode=='main',
        output_bytes=sum(p.stat().st_size for p in root.rglob('*') if p.is_file()),raw_files=len(inv),
        archive_inventory_sha256=sha(archive/'archive_inventory.json'),receipt_sha256=sha(root/(mode+'_verification.json')),run_root=str(root.resolve()),independent_controls=controls)
