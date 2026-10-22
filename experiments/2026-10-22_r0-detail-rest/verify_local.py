"""残6戦の接続・初回回収ゲート・保存セルをstdlibだけで検査。"""
import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from common import HERE,ROOT,read,save,sha
import build
import launch


def main():
    spec=read(HERE/'campaign.json');manifest=read(HERE/'build_manifest.json');plan=read(HERE/'implementation/plan.json')
    checks=[]
    assert spec['planned_matches']==6 and spec['authorized_job_ids']==['remaining'] and len(spec['jobs'])==1
    assert [(c['opponent'],c['color'],c['seed']) for c in plan['cards'][2::2]]==[('C0','Blue',26110140),('A25','Red',26110141),('B26','Blue',26110140)]
    checks.append('remaining six only; original first two not rerun')
    old=ROOT/'experiments/2026-10-22_r0-detail-first'
    assert spec['detail_plan_sha256']==sha(old/'implementation/plan.json')==sha(HERE/'implementation/plan.json')
    assert spec['detail_build_sha256']==sha(old/'implementation/build_manifest.json')==sha(HERE/'implementation/build_manifest.json')
    for n,h in spec['implementation_files'].items():assert sha(HERE/'implementation'/n)==h==sha(old/'implementation'/n)
    checks.append('exact accepted 405 implementation and plan')
    assert spec['prior_first_stage_deadline_utc']==read(old/'campaign.json')['stage_deadline_utc']
    assert spec['stage_deadline_utc']!=spec['prior_first_stage_deadline_utc']
    assert read(old/'state.json')['status']=='complete'
    checks.append('new user-authorized stage budget; old completed deadline untouched')
    proof=spec['first_pair_inheritance'];receipt=proof['report']
    assert proof['completion_sha256']==sha(old/'completion.json') and proof['report_sha256']==sha(ROOT/read(old/'completion.json')['recovery_report_path'])
    assert hashlib.sha256(proof['saved_audit_text'].encode()).hexdigest()==receipt['saved_version_audit_sha256']
    checks.append('first API completion and saved audit bytes bound')
    state=dict(jobs={'remaining':dict(attempts=[])})
    reserve=launch.resource(spec,state);assert reserve['fits']
    bad=copy.deepcopy(state);bad['jobs']['remaining']['attempts']=['missing'+str(i) for i in range(10)]
    assert not launch.resource(spec,bad)['fits']
    checks.append('all raw plus ZIP and retry reservation; cap refusal')
    b=spec['budget'];lease=spec['jobs'][0]['all_raw_lease_bytes']
    allocation=dict(status='reserved',stage='remaining',plan_sha256=spec['detail_plan_sha256'],build_manifest_sha256=spec['detail_build_sha256'],retained_bytes=b['baseline_retained_bytes'],stage_all_raw_lease_bytes=lease,other_active_reservations_bytes=b['future_remaining_reserved_bytes'],retry_reserved_bytes=lease,deadline_utc=spec['stage_deadline_utc'])
    allocation['total_reserved_bytes']=sum(allocation[k] for k in ('retained_bytes','stage_all_raw_lease_bytes','other_active_reservations_bytes','retry_reserved_bytes'))
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);build.notebook(spec,spec['jobs'][0],dict(allocation=allocation),d)
        nb=read(d/'notebook.ipynb');from recover import codes
        assert len(codes(nb))==4
        first=ast.parse(nb['cells'][0]['source']);bindings={n.targets[0].id:ast.literal_eval(n.value) for n in first.body[:5]}
        assert {n:hashlib.sha256(v.encode()).hexdigest() for n,v in bindings['IMPLEMENTATION_FILES'].items()}==spec['implementation_files']
        assert {n:hashlib.sha256(v.encode()).hexdigest() for n,v in bindings['HELPER_FILES'].items()}==spec['helpers_sha256']
        checks.append('all four cells and exact embedded implementation/helper bytes')
        third=nb['cells'][2]['source']
        assert "'--stage','remaining'" in third and "'--first-recovery'" in third and "'native_completed_matches']==6" in third
        checks.append('native six and required recovered-first gate connected')
        metadata=dict(currentVersionNumber=1,isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,dockerImage=spec['docker_image'],datasetDataSources=[spec['dataset_input']],kernelDataSources=spec['kernel_inputs'],language='python',kernelType='notebook')
        launch.metadata_matches(metadata,spec,{})
        for key,value in [('enableGpu',True),('enableInternet',True),('currentVersionNumber',2)]:
            try:launch.metadata_matches(dict(metadata,**{key:value}),spec,{})
            except AssertionError:pass
            else:raise AssertionError('invalid saved metadata accepted')
        checks.append('CPU private offline exact saved version and Input bindings')
        # 新規プロセスで実際の全原票を検査する。ML/Rayをimportしない。
        program="""import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from contract import read,save,validate_allocation
from run import recovery_gate
root=Path(sys.argv[1]);report=Path(sys.argv[2]);out=Path(sys.argv[3]);allocation=read(sys.argv[4]);plan=read(root/'plan.json')
assert validate_allocation(allocation,'remaining',plan,root=root)>=11100
result=recovery_gate(report,root=root);assert result['status']=='passed' and result['nn_behavior_tolerance']==0
gate=read(report)
for key,value in [('status','bad'),('plan_sha256','bad'),('build_manifest_sha256','bad'),('role','bad')]:
 bad=dict(gate,**{key:value});save(out,bad)
 try:recovery_gate(out,root=root)
 except ValueError:pass
 else:raise AssertionError('tampered first gate accepted')
assert not any(m.split('.')[0] in ('numpy','torch','ray','ASRCAISim1') for m in sys.modules)
"""
        save(d/'allocation.json',allocation)
        done=subprocess.run([sys.executable,'-B','-c',program,str(HERE/'implementation'),str(ROOT/read(old/'completion.json')['recovery_report_path']),str(d/'bad.json'),str(d/'allocation.json')],capture_output=True,text=True,cwd=ROOT)
        assert done.returncode==0,done.stderr
        checks.append('actual first raw/API gate and independent neutrality replay, no ML')
        checks.append('tampered first recovery gate rejected')
        checks.append('all six worst-case time and output allocation verified')
    for path in list(HERE.glob('*.py'))+list((HERE/'implementation').glob('*.py'))+list((HERE/'implementation/build/runtime').glob('*.py')):ast.parse(path.read_text(),feature_version=(3,10))
    checks.append('all sources Python3.10 syntax')
    assert not any(m.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for m in sys.modules)
    checks.append('host imported no ML/native/Ray')
    save(HERE/'verification.json',dict(status='passed',checks=checks,build_manifest_sha256=sha(HERE/'build_manifest.json'),native_matches=0,local_ml_imports=0,api_posts=0,reservation=reserve))
    print(str(len(checks))+' connection checks passed; remaining six only; no local ML/native/POST')


if __name__=='__main__':main()
