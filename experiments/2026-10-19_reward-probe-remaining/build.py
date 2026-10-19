"""検査済み285の計測byteを保持し、残3対6戦だけを接続する。"""
import ast
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FIRST=ROOT/'experiments/2026-10-19_reward-probe-kaggle-retry2'

def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')

def main():
    if (HERE/'job01/execution.json').exists():raise ValueError('allocated attempt cannot be rebuilt')
    source=read(FIRST/'campaign.json');report=read(FIRST/'job01/recovery_report.json')
    archive=FIRST/'job01/recovered';first_root=Path(report['run_root'])
    inventory=read(archive/'inventory.json')
    if set(inventory)!={str(p.relative_to(archive)) for p in archive.rglob('*') if p.is_file() and p!=archive/'inventory.json'}:
        raise ValueError('first archive file set changed')
    for n,pin in inventory.items():
        if sha(archive/n)!=pin['sha256'] or (archive/n).stat().st_size!=pin['bytes']:raise ValueError('first archive changed')
    gate=read(FIRST/'job01/saved_version_audit.json')
    if gate['status']!='passed' or gate['role']!='recovered_first_pair_audit' or gate['kaggle_saved_version_metadata_verified'] is not True:
        raise ValueError('first saved-version gate not passed')
    if report['status']!='api_and_all_files_verified' or report['verified_matches']!=2 or report['audit_sha256']!=sha(FIRST/'job01/saved_version_audit.json') or report['archive_inventory_sha256']!=sha(archive/'inventory.json'):
        raise ValueError('first recovery report changed')
    from recover import codes
    meta=read(archive/'metadata.json')
    if meta['ref']!='masahirotatsuta/defence-ai285' or meta['currentVersionNumber']!=1 or read(archive/'status.json')['status']!='complete':raise ValueError('first actual version changed')
    if meta['dockerImage']!=source['docker_image'] or not meta['isPrivate'] or any(meta[k] is not False for k in ('enableGpu','enableTpu','enableInternet')) or set(meta['kernelDataSources'])!=set(source['kernel_inputs']) or meta['datasetDataSources']!=[source['dataset_input']]:raise ValueError('first actual runtime changed')
    original_notebook=ROOT/source['jobs'][0]['notebook']
    if codes(read(archive/'notebook.ipynb'))!=codes(read(original_notebook)):raise ValueError('first saved code differs')
    shutil.copytree(FIRST/'probe',HERE/'probe',dirs_exist_ok=True)
    for name,pin in source['probe_files_sha256'].items():
        if sha(HERE/'probe'/name)!=pin:raise ValueError('tested probe changed')
    with tempfile.TemporaryDirectory(prefix='d0_first_gate_') as tmp:
        result=Path(tmp)/'audit.json'
        subprocess.run([sys.executable,'-B',str(HERE/'probe/run_d0.py'),'audit-first','--raw',str(first_root/'run'),'--out',str(result)],check=True)
        if read(result)!=read(FIRST/'job01/independent_audit.json'):raise ValueError('first independent re-audit differs')
    plan=read(HERE/'probe/plan.json')
    if gate['binding_sha256']!=sha(HERE/'probe/binding.json'):raise ValueError('first gate binding differs')
    receipt={k:gate[k] for k in ('status','role','binding_sha256','raw_inventory_sha256','kaggle_saved_version_metadata_verified','kernel_ref','version','api_inventory_sha256')}
    job=dict(job=1,requires=[],run_prefix='reward_d0_remaining_',notebook='kaggle_nb/notebooks/reward_d0_remaining.ipynb',blocks=[plan['cards'][i:i+2] for i in (2,4,6)],planned_matches=6)
    spec=copy.deepcopy(source)
    spec.pop('campaign_id',None)
    spec.update(phase='D0_reward_remaining_three_pairs',jobs=[job],kernel_inputs=source['kernel_inputs']+['masahirotatsuta/defence-ai285'],planned_matches=6,planned_full_matches=6,planned_cards=6,additional_diagnostic_matches=6,
        scope='D0 remaining H4 Blue and FrozenL50 Red/Blue baseline/detail six matches only',
        user_authorization='2026-10-19 remaining six matches, continuous monitoring, all-output recovery and neutrality verification',
        preimplementation_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        first_pair_receipt=receipt,first_output_name=first_root.name,
        first_evidence_inventory_sha256=sha(first_root/'evidence_inventory.json'),
        first_completion_sha256=sha(first_root/'completion.json'),first_saved_audit_sha256=sha(FIRST/'job01/saved_version_audit.json'),
        first_saved_notebook_sha256=sha(original_notebook),first_api_metadata_sha256=sha(archive/'metadata.json'))
    spec['campaign_id']='reward_d0_remaining_'+hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()[:20]
    save(HERE/'campaign.json',spec)
    nb=read(original_notebook);first=nb['cells'][0]['source'];first=first[first.index('import hashlib, json, os, shutil, sys, time, uuid, zipfile'):]
    first=first.replace('D0 reward first pair','D0 reward remaining').replace('C0/A/B cold診断','通常/詳細 cold診断')
    marker="    state['status']='inputs_checked'"
    extra="""    candidates=[p.parent for p in find_inputs('/kaggle/input','evidence_inventory.json')
        if p.parent.name==SPEC['first_output_name'] and sha(p)==SPEC['first_evidence_inventory_sha256']]
    assert len(candidates)==1, 'first verified Output 285 missing/ambiguous'
    FIRST_INPUT=candidates[0]
    assert sha(FIRST_INPUT/'completion.json')==SPEC['first_completion_sha256']
    original=read(FIRST_INPUT/'evidence_inventory.json')
    assert set(original)=={str(p.relative_to(FIRST_INPUT)) for p in FIRST_INPUT.rglob('*')
        if p.is_file() and p.name not in ('evidence_inventory.json','completion.json')}
    for n,pin in original.items():
        assert sha(FIRST_INPUT/n)==pin['sha256'] and (FIRST_INPUT/n).stat().st_size==pin['bytes'],n
    assert sha(FIRST_INPUT/'run/inventory.json')==SPEC['first_pair_receipt']['raw_inventory_sha256']
    save(OUT/'first_pair_api_receipt.json',SPEC['first_pair_receipt'])
    save(OUT/'first_input_checked.json',dict(input=str(FIRST_INPUT),inventory_sha256=sha(FIRST_INPUT/'evidence_inventory.json')))
"""
    assert first.count(marker)==1;first=first.replace(marker,extra+marker)
    # API原本の証明はfreeze済みreceipt、native原票の再計算は別途独立に実行する。
    second=nb['cells'][1]['source']
    marker="    state['status']='ready'"
    extra="""    run([PY,'-B',str(PROBE/'run_d0.py'),'audit-first','--raw',str(FIRST_INPUT/'run'),
        '--out',str(OUT/'first_pair_native_reaudit.json')],OUT/'first_pair_reaudit.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=env)
    checked=read(OUT/'first_pair_native_reaudit.json'); expected=SPEC['first_pair_receipt']
    for k in ('status','role','binding_sha256','raw_inventory_sha256'): assert checked[k]==expected[k],k
    assert checked['kaggle_saved_version_metadata_verified'] is False
    assert expected['kaggle_saved_version_metadata_verified'] is True
"""
    assert second.count(marker)==1;second=second.replace(marker,extra+marker)
    third="""assert state['status']=='ready'
try:
    run([PY,'-B',str(PROBE/'run_d0.py'),'run','--base-repo',str(REPO),'--out',str(OUT/'run'),
        '--stage','remaining','--first-recovery',str(OUT/'first_pair_api_receipt.json')],
        OUT/'compare.log',timeout=15000,deadline=DEADLINE,cwd=REPO,env=env)
    state['status']='native_checked'
except BaseException as exc:
    state.update(status='failed',reason=str(exc));raise
finally:save(OUT/'summary.json',state)
"""
    fourth=nb['cells'][3]['source'].replace("['native_completed_matches']==2","['native_completed_matches']==6").replace('matches=2,','matches=6,').replace('D0 first pair complete','D0 remaining six complete')
    definitions=f'RECOVERY_GATES = {{}}\nSPEC = {spec!r}\nJOB = {job!r}\nHELPER_FILES = {ast.literal_eval(next(n.value for n in ast.parse(nb["cells"][0]["source"]).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="HELPER_FILES" for t in n.targets)))!r}\nPROBE_FILES = {ast.literal_eval(next(n.value for n in ast.parse(nb["cells"][0]["source"]).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="PROBE_FILES" for t in n.targets)))!r}\n'
    for i,code in enumerate([definitions+first,second,third,fourth]):
        ast.parse(code);nb['cells'][i].update(source=code,execution_count=None,outputs=[])
    save(ROOT/job['notebook'],nb)
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),notebooks_sha256={job['notebook']:sha(ROOT/job['notebook'])},sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},native_runs=0))
    print('first pair independently re-audited; unchanged tested probe connected to remaining six')

if __name__=='__main__':main()
