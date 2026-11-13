"""全API原票、保存4セル、固定環境、全入力/NN再生、合法traceをHostで独立検査。"""
import hashlib,io,json,lzma,sys,zipfile
from datetime import datetime,timezone
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from recover import codes
from bootstrap_control import total
sys.path.insert(0,str(HERE/'helpers'))
from check_result import check
from d1_check import verify as check_probe
from codec import digest
from stage_io import rows


def verify(attempt):
    arc=attempt/'job01/recovered';inventory=read(arc/'inventory.json');job=read(attempt/'job.json');spec=read(attempt/'spec.json')
    assert set(inventory)=={str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p.name!='inventory.json'}
    for n,pin in inventory.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
    assert {n[6:] for n in inventory if n.startswith('files/')}=={r.get('fileName') or r['fileNameNullable'] for r in read(arc/'output-list.json')}
    meta=read(arc/'metadata.json');assert read(arc/'status.json')['status']=='complete'
    assert meta['isPrivate'] and meta['currentVersionNumber']==1 and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
    assert codes(read(arc/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
    result=dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inventory),raw_bytes=sum(p['bytes'] for p in inventory.values()),performance_samples_added=0)
    if job['phase']=='source':
        found=list((arc/'files').rglob('d1_native_source.zip'));assert len(found)==1 and sha(found[0])==read(HERE/'source_manifest.json')['sha256']
        with zipfile.ZipFile(found[0]) as z:
            assert z.testzip() is None and {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==read(HERE/'source_manifest.json')['members']
        assert total(attempt)<=job['all_raw_cap_bytes'];return result
    invs=list((arc/'files').rglob('evidence_inventory.json'));assert len(invs)==1;out=invs[0].parent;proof=read(invs[0])
    assert set(proof)=={str(p.relative_to(out)) for p in out.rglob('*') if p.is_file() and p.name!='evidence_inventory.json'}
    for n,pin in proof.items():assert sha(out/n)==pin['sha256'] and (out/n).stat().st_size==pin['bytes']
    assert read(out/'summary.json')['status']=='complete_pending_api_recovery'
    environment=read(out/'environment.json');source=read(HERE/'source_manifest.json')['base']
    assert environment['distribution_version']=='1.2.0' and {n:v['sha256'] for n,v in environment['installed_wheels'].items()}==source['spec']['distribution']['wheels']
    checks=[];probes=[];sizes=[];times=[]
    for card in job['cards']:
        d=out/'matches'/card['card_id'];assert read(d/'card.json')==card
        c=check(d,card);assert c==read(d/'check.json');checks.append(c)
        p=check_probe(d);assert p==read(d/'probe_check.json');probes.append(p)
        stream=read(d/'stream_manifest.json');h=hashlib.sha256();size=0;count=0
        with lzma.open(d/'calls.jsonl.xz','rb') as f:
            for line in f:h.update(line);size+=len(line);count+=1
        assert stream['completed'] and stream['uncompressed_sha256']==h.hexdigest() and stream['uncompressed_bytes']==size and stream['rows']==count
        previous=None;cold=0
        for r in rows(d/'calls.jsonl.xz'):
            if r['kind']=='header':previous=digest(r['initial_rng']);continue
            if r['kind']=='external_rng':previous=digest(r['state']);continue
            assert r['rng_before']==previous;previous=r['rng_after'];cold+=r['cold'];assert r['mask']['restored']
        assert cold==2
        replay=read(d/'replay.json');assert replay['status']=='passed' and replay['input_sha256']==sha(d/'calls.jsonl.xz') and replay['exact_policy_actions_NN_hidden_RNG'] and replay['combined_both_teams_order']
        assert len(replay['proofs'])==2 and replay['proofs'][0]['calls']>0 and replay['proofs'][0]['output_sha256']==replay['proofs'][1]['output_sha256']
        sizes.append(total(d));times.append(read(d/'timing.json')['all_case_seconds']);assert total(d)<=16*1024**2
    left,right=[out/'matches'/c['card_id'] for c in job['cards']]
    assert read(left/'initial_physics.json')==read(right/'initial_physics.json')
    for k in ('cpu_identity','cpu_affinity','seed','python_executable'):assert read(left/'metrics.json')[k]==read(right/'metrics.json')[k]
    assert total(attempt)<=job['all_raw_cap_bytes']
    result.update(output_root=str(out),checks=checks,probes=probes,verified_matches=2,case_bytes=sizes,case_seconds=times,
                  notebook_wall_seconds=read(out/'job_timing.json')['notebook_wall_seconds'],initial_physics_equal=True,
                  full_closed_loop_scores_equality_required=False,reason='same-seed IRST UUID ordering can change per process; exact saved-input replay and reversible deploy AST required')
    return result


def reforecast(report):
    job=next(j for j in read(HERE/'plan.json')['jobs'] if j['id']=='native_001')
    setup=max(0,report['notebook_wall_seconds']-sum(report['case_seconds']))
    case=max(report['case_seconds'])*1.5;size=max(report['case_bytes'])*1.5
    bound=setup*1.5+2*case+600
    remaining=(datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])-datetime.now(timezone.utc)).total_seconds()
    assert size<=16*1024**2 and bound<=job['session_seconds'] and 2*size+8*1024**2<=job['all_raw_cap_bytes']
    assert 2*bound+3600<=remaining,'rest plus one retry plus export cannot fit phase deadline'
    save(HERE/'first_pair_gate.json',dict(status='passed',first_report_sha256=sha(HERE/'accepted/native_001.json'),both_raw_recovered=True,
        exact_saved_policy_replay=True,reversible_Agent_AST_and384_cases=True,projected_case_bytes=size,projected_pair_seconds=bound,
        rest_plus_retry_and_export_seconds=2*bound+3600,remaining_seconds=remaining,score_improvement_claimed=False))
