"""固定Phase1だけを8個の4セルNotebookへ展開。外部API・native/model読込みなし。"""
import ast
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PLAN = ROOT/'experiments/2026-10-15_loss-driven-plan'
PREVIOUS = ROOT/'experiments/2026-10-14_l50-final-zip-check-resume2'
FROZEN = ROOT/'experiments/2026-10-12_simulator-v110-cpu-smoke/recovered/files/v110_cpu_smoke_20261011T174313Z_c28c9d/v110_runtime_bundle'


def read(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p, v): p.write_text(json.dumps(v, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


FIRST = '''import hashlib, json, os, shutil, sys, time, uuid, zipfile
from pathlib import Path
from datetime import datetime, timezone
STARTED=time.monotonic(); DEADLINE=STARTED+14400
OUT=Path('/kaggle/working')/(JOB['run_prefix']+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:6])
OUT.mkdir(); HELPERS=OUT/'helpers'; HELPERS.mkdir()
for name,content in HELPER_FILES.items():
    (HELPERS/name).write_text(content)
    assert hashlib.sha256((HELPERS/name).read_bytes()).hexdigest()==SPEC['helpers_sha256'][name]
sys.path.insert(0,str(HELPERS))
from evidence import read, save, sha
from artifacts import VENV, find_inputs, probe_offline, extract_zip
from distribution import select_distribution
from runtime import run
save(OUT/'campaign.json',SPEC); save(OUT/'job.json',JOB)
save(OUT/'recovery_gates.json',RECOVERY_GATES)
state=dict(status='preparing',job=JOB['job'],campaign_id=SPEC['campaign_id'],completed_pairs=[],
    active_match=None,performance_samples_added=0,shadow_only=True,submitted=False,
    phase1_started_utc=RECOVERY_GATES.get('1',{}).get('phase1_started_utc',datetime.now(timezone.utc).isoformat()))
DEADLINE=min(DEADLINE,STARTED+86400-(datetime.now(timezone.utc)-datetime.fromisoformat(state['phase1_started_utc'])).total_seconds())
save(OUT/'summary.json',state)
try:
    assert set(RECOVERY_GATES)=={str(n) for n in JOB['requires']}, '前段のAPI原本回収後にrelease_job.pyで解除してください'
    assert time.monotonic() < DEADLINE, 'Phase1の24時間上限。未開始カードを保持し自動再試行しません'
    assert not VENV.exists(), '新しいCPUセッションが必要です'
    assert shutil.disk_usage(OUT).free >= 10*1024**3
    network=probe_offline()
    bundles=[p.parent for p in find_inputs('/kaggle/input','bundle_manifest.json') if sha(p)==SPEC['bundle_manifest_sha256']]
    assert len(bundles)==1, 'defence-ai226保存版1をInputへ追加してください'
    BUNDLE=bundles[0]
    for name,expected in SPEC['bundle_files'].items(): assert sha(BUNDLE/name)==expected,name
    DIST=select_distribution('/kaggle/input',SPEC['distribution'])
    save(OUT/'input_bundle_manifest.json',read(BUNDLE/'bundle_manifest.json'))
    save(OUT/'distribution_manifest.json',SPEC['distribution'])
    # runtimeや重みの作業コピーをOutputに再保存しない。
    REPO=Path('/tmp')/('lossdiag_eval_'+OUT.name)
    REPO.mkdir()
    for name in SPEC['bundle_files']:
        if name.startswith('payload/eval/'):
            dest=REPO/name[len('payload/eval/'):]; dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(BUNDLE/name,dest)
    extract_zip(BUNDLE/SPEC['zip_name'],REPO/'SubmissionAgent',SPEC['agent_files'],SPEC['zip_sha256'])
    with zipfile.ZipFile(BUNDLE/SPEC['zip_name']) as z:
        files={n:z.read(n) for n in z.namelist()}
    assert {n:hashlib.sha256(v).hexdigest() for n,v in files.items()}==SPEC['agent_files']
    files['__init__.py']=(HELPERS/'candidate_agent.py').read_bytes()
    files['static_mask.py']=(HELPERS/'static_mask.py').read_bytes()
    assert {n:hashlib.sha256(v).hexdigest() for n,v in files.items()}==SPEC['l50_files']
    (OUT/'submission').mkdir(); final_zip=OUT/'submission'/SPEC['l50_zip_name']
    with zipfile.ZipFile(final_zip,'x',compression=zipfile.ZIP_STORED) as z:
        for name,data in sorted(files.items()):
            info=zipfile.ZipInfo(name,date_time=(2026,10,14,0,0,0)); info.compress_type=zipfile.ZIP_STORED
            info.create_system=3; info.external_attr=0o100644<<16; z.writestr(info,data)
    assert sha(final_zip)==SPEC['l50_zip_sha256']
    extract_zip(final_zip,REPO/'FinalL50',SPEC['l50_files'],SPEC['l50_zip_sha256'])
    for name,expected in SPEC['archives']['H4']['members'].items(): assert sha(REPO/'H4'/name)==expected
    save(OUT/'inputs_checked.json',dict(network_check=network,l50_zip_sha256=sha(final_zip),
        runtime_sha256=SPEC['runtime_sha256'],input_bundle=str(BUNDLE),distribution=str(DIST)))
    state['status']='inputs_checked'
except BaseException as exc:
    state.update(status='failed',reason=str(exc)); raise
finally: save(OUT/'summary.json',state)
print('Phase1保存先:',OUT,'今回',len(JOB['cards']),'カード。通常/記録の同CPU対、行動変更なし。',flush=True)
'''

SECOND = '''assert state['status']=='inputs_checked'
try:
    run([sys.executable,str(HELPERS/'restore_runtime.py'),str(BUNDLE/'runtime.tar.gz'),str(OUT/'input_bundle_manifest.json')],
        OUT/'restore_runtime.log',timeout=2700,deadline=DEADLINE)
    PY=str(VENV/'bin/python')
    env=dict(os.environ,MPLBACKEND='Agg',CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',
        OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=os.pathsep.join([str(REPO),str(HELPERS)]),
        PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',LOSS_DIAGNOSTICS_SESSION=OUT.name)
    env.pop('PIP_CONSTRAINT',None); env.pop('PIP_REQUIREMENT',None)
    run([PY,str(HELPERS/'check_runtime.py'),str(OUT/'environment.json'),str(OUT/'distribution_manifest.json'),str(DIST)],
        OUT/'environment.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=env)
    assert read(OUT/'environment.json')==SPEC['bundle_environment']
    run([PY,str(HELPERS/'verify_job.py'),'prerequisites',str(OUT),'/kaggle/input'],
        OUT/'prerequisites.log',timeout=1200,deadline=DEADLINE,cwd=REPO,env=env)
    state['status']='ready'
except BaseException as exc:
    state.update(status='failed',reason=str(exc)); raise
finally: save(OUT/'summary.json',state)
'''

THIRD = '''assert state['status']=='ready' and not state['completed_pairs']
try:
    for index in range(0,len(JOB['cards']),2):
        # 1対を完了・検査・保存できる予算がなければ未開始のまま残す。
        if time.monotonic()+2*1800+240 >= DEADLINE:
            state['status']='pending_budget'; raise TimeoutError('次の固定対の時間予算不足。再抽選せず未開始を残します')
        pair=[]
        for card in JOB['cards'][index:index+2]:
            dest=OUT/'matches'/(card['phase']+'_'+card['pair_id']+'_'+card['variant']); dest.mkdir(parents=True)
            save(dest/'card.json',card); state['active_match']=str(dest.relative_to(OUT)); save(OUT/'summary.json',state)
            match_env=dict(env,PYTHONHASHSEED=str(card['seed']))
            run([PY,str(HELPERS/'run_match.py'),str(dest),str(dest/'card.json'),str(OUT/'campaign.json')],
                dest/'match.log',timeout=1800,deadline=DEADLINE,cwd=REPO,env=match_env)
            pair.append(dest)
        checked=OUT/('pair_'+str(index//2+1)+'.json')
        run([PY,str(HELPERS/'verify_pair.py'),str(pair[0]),str(pair[1]),str(checked)],
            OUT/('pair_'+str(index//2+1)+'.log'),timeout=180,deadline=DEADLINE,cwd=REPO,env=env)
        assert read(checked)['status']=='passed'
        state['completed_pairs'].append(checked.name); state['active_match']=None
        save(OUT/'summary.json',state)
        total=sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())
        assert total <= 2*1024**3 and shutil.disk_usage(OUT).free >= 10*1024**3
        print('同CPU中立性検査合格:',JOB['cards'][index]['pair_id'],flush=True)
    state['status']='pairs_complete'
except BaseException as exc:
    if state['status']!='pending_budget': state['status']='failed'
    state['reason']=str(exc); raise
finally: save(OUT/'summary.json',state)
'''

FOURTH = '''assert state['status']=='pairs_complete'
try:
    run([PY,str(HELPERS/'verify_job.py'),'complete',str(OUT)],OUT/'complete.log',
        timeout=600,deadline=DEADLINE,cwd=REPO,env=env)
    state.update(status='job_complete_pending_recovery',elapsed_seconds=time.monotonic()-STARTED,
        receipt_sha256=sha(OUT/'phase1_receipt.json'))
except BaseException as exc:
    state.update(status='failed',reason=str(exc)); raise
finally: save(OUT/'summary.json',state)
print('Phase1指定対完了。保存版の回収・版/コード/Inputの照合は未実施。性能採用なし。',flush=True)
'''


def build():
    schedule = read(PLAN/'schedule.json'); pins = read(PLAN/'source_manifest.json')
    base = read(PREVIOUS/'campaign.json')
    helpers = {p.name: p.read_text() for p in (FROZEN/'helpers').glob('*.py')}
    for name in ('candidate_agent.py','static_mask.py'): helpers[name] = (PREVIOUS/name).read_text()
    names = ['evidence.py','shadow.py','native_hooks.py','truth.py','run_match.py','verify_pair.py','diagnose.py',
             'verify_job.py','nn_tree.py','logits_check.py','trace_io.py','missile_state.py']
    for name in names: helpers[name] = (HERE/name).read_text()
    jobs = []
    stages = [('phase1_cold_prefix',[2,6,4]), ('phase1_neutrality',[2,6,4]), ('phase1_known_diagnosis',[4,4])]
    for stage, sizes in stages:
        start = 0
        for size in sizes:
            n = len(jobs)+1
            jobs.append(dict(job=n,run_prefix=f'lossdiag_retry2_p1_j{n:02d}_',requires=list(range(1,n)),
                cards=schedule[stage][start:start+size],notebook=f'kaggle_nb/notebooks/loss_diagnostics_retry2_phase1_j{n:02d}.ipynb'))
            start += size
        assert start == len(schedule[stage])
    spec = dict(base)
    spec.update(jobs=jobs,campaign_id='pending',preimplementation_commit='b14c8aa',
        preregistration_commit='2559af4',seeds=sorted({c['seed'] for j in jobs for c in j['cards']}),
        primary='Phase1 exact logging neutrality and preregistered mechanical support; no performance adoption',secondary=None,
        archives=pins['archives'],planned_cold_prefix=12,planned_full_matches=20,planned_matches=20,
        planned_cards=32,max_parallel=1,allowed_max_parallel=2,monitor_hours=24,phase=1,
        performance_samples_added=0,shadow_only=True,candidate_selected=False,submitted=False,
        status='implemented_pending_native_cold_pair',cpp_rng_internal_state_captured=False,
        plan_files_sha256={p.name:sha(p) for p in PLAN.iterdir() if p.is_file()},
        helpers_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in helpers.items()})
    identity = json.dumps(spec,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
    spec['campaign_id']='lossdiag_phase1_'+hashlib.sha256(identity).hexdigest()[:20]
    save(HERE/'campaign.json',spec)
    notebooks = {}
    for job in jobs:
        first=f'RECOVERY_GATES = {{}}\nSPEC = {spec!r}\nJOB = {job!r}\nHELPER_FILES = {helpers!r}\n'+FIRST
        cells = [first, SECOND, THIRD, FOURTH]
        for cell in cells: ast.parse(cell)
        nb = dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3'),
            language_info=dict(name='python',version='3.10')),cells=[dict(cell_type='code',id=f'cell-{i+1}',metadata={},
            execution_count=None,outputs=[],source=s) for i,s in enumerate(cells)])
        save(ROOT/job['notebook'],nb); notebooks[job['notebook']] = sha(ROOT/job['notebook'])
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),notebooks_sha256=notebooks,
        sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},native_execution_performed=False,
        planned_cold_prefix=12,planned_full_matches=20,preimplementation_commit='b14c8aa'))
    print('Phase1: 8 Notebooks / 12 cold prefixes + 20 full matches. No POST/native/model load.')


if __name__ == '__main__': build()
