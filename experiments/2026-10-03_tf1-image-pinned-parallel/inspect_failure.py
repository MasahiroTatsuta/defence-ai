"""Verify v1 setup failure with all archived artifacts; no simulator."""
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PREVIOUS=ROOT/'experiments/2026-10-03_tf1-resumption'
sys.path.insert(0,str(PREVIOUS))
from common import read,save,sha,code_hashes,check_notebook

def inspect():
    spec=read(PREVIOUS/'manifest.json');dest=PREVIOUS/'batch01_recovered';check=PREVIOUS/'batch01_recovery_checks'
    index=read(check/'output-index.json');names=[r.get('fileName') or r['fileNameNullable'] for r in index]
    assert len(names)==len(set(names))==69 and len({n.split('/')[0] for n in names})==1
    run=dest/'files'/names[0].split('/')[0];state=read(run/'summary.json')
    inventory=read(check/'inventory.json');assert len(inventory)==73
    assert set(inventory)==set(names)|{'api/'+n for n in ('defence-ai18.ipynb','kernel-metadata.json','kernel-log.json','kernel-log.txt')}
    for n,v in inventory.items():
        p=dest/n[4:] if n.startswith('api/') else dest/'files'/n
        assert sha(p)==v['sha256'] and p.stat().st_size==v['bytes'],n
    meta=read(dest/'kernel-metadata.json');prior=read(ROOT/'experiments/2026-10-03_tf1-baseline-diagnostic/recovered/kernel-metadata.json')
    assert meta['id']==136850673 and meta['currentVersionNumber']==1
    assert meta['isPrivate'] and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['kernelDataSources']==['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11']
    assert code_hashes(read(dest/'defence-ai18.ipynb'))==code_hashes(check_notebook(1,spec))
    assert read(check/'status.json')['status']=='error'
    assert state['comparison']==read(run/'comparison_spec.json')==spec and state['plan_id']==spec['plan_id']
    assert state['status']=='failed' and state['matches']==[] and state['error_matches']==0 and state['active_match'] is None
    assert state['reason'].startswith('終了コード1: ') and not (run/'matches').exists()
    assert not (run/'environment.json').exists()
    for n,h in spec['helper_sha256'].items():assert sha(run/'helpers'/n)==h,n
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n)==h,n
    assert sha(run/spec['base_spec']['zip_name'])==spec['base_spec']['zip_sha256']
    assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
    for v in spec['weight_manifest']['candidates'].values():
        p=run/'weights_input'/v['file'];assert sha(p)==v['sha256'] and p.stat().st_size==v['bytes']
    log=(run/'restore_runtime.log').read_text()
    assert "FileNotFoundError: [Errno 2] No such file or directory: '/usr/bin/python3.10'" in log
    assert 'system_fingerprint' in log and meta['dockerImage']!=prior['dockerImage']
    return dict(status='setup_failure_recovered_verified',kernel='masahirotatsuta/defence-ai18',version=1,
        kernel_id=meta['id'],run_id=run.name,plan_id=spec['plan_id'],output_files_verified=69,api_files_verified=4,
        inventory_sha256=sha(check/'inventory.json'),recovered_bytes=sum(v['bytes'] for v in inventory.values()),
        original_failed_status_preserved=True,completed_new_matches=0,match_errors=0,setup_errors=1,
        failure_stage='restoring_environment',reason='missing /usr/bin/python3.10 in changed Kaggle base image',
        failed_docker_image=meta['dockerImage'],previous_verified_docker_image=prior['dockerImage'],
        previous_verified_kernel='masahirotatsuta/defence-ai17',performance_status='not_evaluable',
        reused_completed_matches=12,outstanding_matches=148,auto_adopt=False)

if __name__=='__main__':
    report=inspect();save(HERE/'failure_recovery.json',report);print(json.dumps(report,ensure_ascii=False))
