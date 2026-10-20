"""291で検証済みのR1実装を継承した本学習4セル。起動・モデルロードなし。"""
import ast
import base64
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
from pathlib import Path
import tempfile
import zipfile
from common import HERE, ROOT, read, save, sha
from audit import verify_prior_local, SMOKE
from contract import SMOKE_SECONDS, PAIR_MINIMUM

IMPLEMENTATION = ROOT / 'experiments/2026-10-19_reward-r1'
SOURCE = ROOT / 'experiments/2026-10-17_gpu-pool-main/job01/recovered/files/gpu_pool_main_20261017T054846Z_7cf82a'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


THIRD = '''assert state['status']=='environment_checked'
try:
    from contract import PAIR_MINIMUM,SMOKE_SECONDS
    assert DEADLINE-time.monotonic()>PAIR_MINIMUM, 'insufficient time for fresh smoke before both full 3h arms'
    smoke_deadline=min(DEADLINE-PAIR_MINIMUM,time.monotonic()+SMOKE_SECONDS)
    state['fresh_smoke_budget_seconds']=smoke_deadline-time.monotonic()
    print('新8疎通の上限秒:',round(state['fresh_smoke_budget_seconds'],1),'本学習と検査の予約秒:',PAIR_MINIMUM,flush=True)
    state['status']='fresh_smoke_running';snapshot()
    run([PY,'-B',str(OUT/'run_smoke.py'),'--root',str(OUT)],OUT/'smoke_pair.log',
        timeout=smoke_deadline-time.monotonic(),deadline=smoke_deadline,cwd=REPO,env=env)
    cpu_env=dict(env,CUDA_VISIBLE_DEVICES='')
    run([PY,'-B',str(OUT/'native_smoke.py'),str(OUT)],OUT/'smoke_cpu_verification.log',
        timeout=min(600,smoke_deadline-time.monotonic()),deadline=smoke_deadline,cwd=REPO,env=cpu_env)
    assert json.loads((OUT/'native_verification.json').read_text())['status']=='passed'
    state['status']='fresh_smoke_verified'
except BaseException as exc:
    state.update(status='failed',reason=str(exc));raise
finally:snapshot()
'''

FOURTH = '''assert state['status']=='fresh_smoke_verified'
try:
    from contract import PAIR_MINIMUM,VERIFY_SECONDS
    assert DEADLINE-time.monotonic()>=PAIR_MINIMUM, 'insufficient time for both full 3h arms'
    state.update(status='main_running',main_started=True);snapshot()
    run([PY,'-B',str(OUT/'run_main.py'),str(OUT)],OUT/'main_pair.log',
        timeout=DEADLINE-time.monotonic()-VERIFY_SECONDS,deadline=DEADLINE-VERIFY_SECONDS,cwd=REPO,env=env)
    run([PY,'-B',str(OUT/'native_main.py'),str(OUT)],OUT/'main_cpu_verification.log',
        timeout=VERIFY_SECONDS,deadline=DEADLINE,cwd=REPO,env=cpu_env)
    assert json.loads((OUT/'main_verification.json').read_text())['status']=='passed'
    assert json.loads((OUT/'candidate_pair.json').read_text())['status']=='passed'
    assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=1024**3
    state.update(status='passed_pending_api_recovery',main_started=True)
except BaseException as exc:
    state.update(status='failed',reason=str(exc));raise
finally:
    snapshot()
    print('R0/R1本学習終了:',state['status'],OUT,flush=True)
'''


def build():
    if (HERE / 'job01/execution.json').exists():
        raise ValueError('cannot rebuild allocated execution')
    prior = verify_prior_local()
    live = read(HERE / 'live_readiness.json')
    if live['status'] != 'read_only_live_checks_passed' or live['prior_gate_sha256'] != prior['recovery_report_sha256']:
        raise ValueError('read-only live readiness missing or prior gate changed')
    preparation = module('r1_preparation', IMPLEMENTATION / 'prepare.py')
    old = module('verified_smoke_build', SMOKE / 'build.py')
    name = 'reward_r1_main_retry2_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    runtime = Path('/kaggle/working') / name
    original_inventory = read(SOURCE / 'inventory.json')
    with tempfile.TemporaryDirectory(prefix='r1_main_build_') as temp:
        staged = Path(temp) / 'runtime'
        preparation.prepare(staged, runtime)
        for item, pin in original_inventory.items():
            if item.startswith('module/') or item in ('constraints.txt', 'distribution.json', 'training_spec.json'):
                path = SOURCE / item
                if sha(path) != pin['sha256'] or path.stat().st_size != pin['bytes']:
                    raise ValueError('frozen environment source differs')
                target = staged / item
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
        own = ('gpu_verify.py', 'model_recipe.py', 'run_smoke.py', 'native_smoke.py',
               'native_main.py', 'run_main.py', 'prior_input.py', 'contract.py', 'common.py',
               'audit_smoke.py')
        for item in own:
            (staged / item).write_bytes((HERE / item).read_bytes())
        (staged / 'helpers/pool_hooks.py').write_bytes((HERE / 'pool_hooks.py').read_bytes())
        (staged / 'storage_policy.json').write_bytes((HERE / 'storage_policy.json').read_bytes())
        save(staged / 'prior_gate.json', prior)
        save(staged / 'gpu_budget.json', live['gpu_budget'])
        outputs = {str(p.relative_to(staged)): sha(p) for p in sorted(staged.rglob('*')) if p.is_file() and p.name != 'manifest.json'}
        old_manifest = read(SMOKE / 'campaign.json')['prepared_files_sha256']
        for item in old_manifest:
            if item == 'native_verify.py' or item.startswith(('smoke/', 'main/')) or item == 'helpers/pool_hooks.py':
                continue
            if outputs.get(item) != old_manifest[item]:
                raise ValueError('previously GPU-verified runtime changed: ' + item)
        manifest = read(staged / 'manifest.json')
        manifest.update(output_sha256=outputs, kind='r0_r1_main', prior_saved_version='defence-ai291/v1')
        save(staged / 'manifest.json', manifest)
        files = {str(p.relative_to(staged)): p.read_bytes() for p in sorted(staged.rglob('*'))
                 if p.is_file() and p != staged / 'repo/C0/model.pth'}
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as archive:
            for item, data in files.items():
                archive.writestr(item, data)
        compressed = buf.getvalue()
    binding = read(SOURCE / 'binding.json')
    spec = dict(kind='reward_r1_gpu_main', mode='main',
        scope='fresh 8 smoke, R0/R1 10800s each, full recovery; no CPU performance/submission',
        runtime_root=str(runtime), run_prefix=name, gpu_image=prior['gpu_image'],
        dataset='masahirotatsuta/asrc-simulator-v110-20261012',
        kernel_inputs=['masahirotatsuta/defence-ai270', 'masahirotatsuta/defence-ai291'],
        source_inventory_sha256=preparation.PINS['inventory.json'], initial_weight_sha256=binding['initial_weight_sha256'],
        archive_sha256=hashlib.sha256(compressed).hexdigest(), manifest_sha256=hashlib.sha256(files['manifest.json']).hexdigest(),
        notebook='kaggle_nb/notebooks/reward_r1_main_retry2.ipynb', execution_budget_seconds=live['gpu_budget']['execution_budget_seconds'],
        gpu_budget=live['gpu_budget'], prior_gate=prior, order=['R0', 'R1'],
        scenario_seeds=[26111000, 26111001, 26111002, 26111003], replay_seed=26115001,
        main_scenario_seed_first=26120000, main_scenario_seed_last=26122047, main_replay_seed=26124001,
        alpha={'R0': 1, 'R1': 0}, matches_per_arm=4, min_optimizer_updates_per_arm=32,
        prepared_files_sha256=outputs, implementation_spec_sha256=sha(IMPLEMENTATION / 'implementation_spec.json'),
        storage_policy_sha256=sha(HERE / 'storage_policy.json'))
    save(HERE / 'campaign.json', spec)
    prior_code = '''    gate=json.loads((OUT/'prior_gate.json').read_text())
    prior=[p for p in find_inputs('/kaggle/input','evidence_inventory.json') if digest(p)==gate['native_inventory_sha256']]
    assert len(prior)==1, 'verified 291 Input missing/ambiguous'
    from prior_input import verify as verify_prior
    write(OUT/'prior_input_check.json',verify_prior(prior[0].parent,gate))
'''
    marker = "    DIST=select_distribution"
    bootstrap_marker = '    sys.path.insert(0,str(HELPERS))'
    if old.FIRST.count(bootstrap_marker) != 1 or old.FIRST.count(marker) != 1:
        raise ValueError('frozen first-cell import bootstrap marker changed')
    first = old.FIRST.replace(bootstrap_marker, '    sys.path.insert(0,str(OUT))\n' + bootstrap_marker)
    first = first.replace(marker, prior_code + marker).replace('R0/R1 GPU疎通の実処理開始:', 'R0/R1本学習Notebookの実処理開始:')
    cells = ['SPEC = ' + repr(spec) + '\nARCHIVE = ' + repr(base64.b64encode(compressed).decode()) + '\n' + first,
             old.SECOND, THIRD, FOURTH]
    for cell in cells:
        ast.parse(cell, feature_version=(3, 10))
    save(ROOT / spec['notebook'], dict(nbformat=4, nbformat_minor=5,
        metadata=dict(kernelspec=dict(display_name='Python 3', language='python', name='python3'), language_info=dict(name='python', version='3.10')),
        cells=[dict(cell_type='code', id='r1-main-'+str(i+1), metadata={}, execution_count=None, outputs=[], source=cell) for i, cell in enumerate(cells)]))
    save(HERE / 'build_manifest.json', dict(campaign_sha256=sha(HERE / 'campaign.json'), notebook_sha256=sha(ROOT / spec['notebook']),
        sources_sha256={p.name: sha(p) for p in sorted(HERE.glob('*.py'))},
        implementation_sources_sha256={p.name: sha(p) for p in sorted(IMPLEMENTATION.glob('*.py'))},
        monitoring_sources_sha256={'kaggle_nb/'+n: sha(ROOT/'kaggle_nb'/n) for n in ('fetch_kernel.py', 'follow_logs.py', 'response_watch.py')},
        live_readiness_sha256=sha(HERE / 'live_readiness.json')))
    print('main Notebook prepared; source files', len(outputs), 'budget', spec['execution_budget_seconds'], 'POST 0')


if __name__ == '__main__':
    build()
