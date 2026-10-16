"""Phase2固定bindingと4セルNotebook2本を生成。通信/native/モデル読込みなし。"""
import ast
import copy
import hashlib
import json
from pathlib import Path

from binding import select_events, verify_roots
from evidence import read, save, sha

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PHASE1 = ROOT/'experiments/2026-10-16_loss-diagnostics-retry2'
PLAN = ROOT/'experiments/2026-10-15_loss-driven-plan'


def phase1_proofs():
    roots, proofs = {}, {}
    for n in range(1,9):
        archive = PHASE1/f'job{n:02d}/recovered'
        report = read(archive.parent/'recovery_report.json')
        assert report['status'] == 'job_complete_api_and_files_verified'
        inventory = read(archive/'inventory.json')
        for name, record in inventory.items():
            path = archive/name
            assert path.stat().st_size == record['bytes'] and sha(path) == record['sha256']
        assert report['archive_inventory_sha256'] == sha(archive/'inventory.json')
        root, = (archive/'files').iterdir(); roots[str(n)] = root
        proofs[str(n)] = dict(kernel_ref=report['kernel_ref'],version=1,kernel_id=report['kernel_id'],
            recovery_report_sha256=sha(archive.parent/'recovery_report.json'),
            archive_inventory_sha256=sha(archive/'inventory.json'),
            files_sha256={name:sha(root/name) for name in
                ('phase1_receipt.json','campaign.json','evidence_inventory.json','mechanical_support.json') if (root/name).exists()})
    verify_roots(roots,proofs)
    return roots, proofs


def base_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location('phase1_notebook_template', PHASE1/'build_notebooks.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def build():
    assert not any(HERE.glob('job*/recovered')), '実行開始後に再生成しない'
    roots, proofs = phase1_proofs()
    events = select_events(roots)
    cards = copy.deepcopy(read(PLAN/'schedule.json')['phase2_pilot'])
    for card in cards:
        card['seed'] = events[card['color']]['seed'] if card['opponent'] == 'BenchMark' else 26101502
        if card['variant'] == 'selected_candidate': card['variant'] = 'NR1'
    binding = dict(branch='NR1',phase=2,preregistration_commit='2559af4',preimplementation_commit='870be59',
        plan_sha256=sha(PLAN/'plan.md'),rule_sha256=sha(ROOT/'experiments/2026-10-13_submission-improvement-plan/design.json'),
        selection='min(seed,opponent,time,asset) per color; no outcome/score',
        primary_events=events,phase1_proofs=proofs,cards=cards,
        candidate_source_sha256={n:sha(HERE/n) for n in ('native_hooks.py','shadow.py','run_match.py')},
        performance_samples_added=0,candidate_selected=False,native_execution_performed=False)
    save(HERE/'binding.json',binding)
    template = base_module(); base = read(PHASE1/'campaign.json')
    first_nb = read(ROOT/base['jobs'][0]['notebook'])
    tree = ast.parse(first_nb['cells'][0]['source'])
    payload = next(n for n in tree.body if isinstance(n,ast.Assign) and
                   isinstance(n.targets[0],ast.Name) and n.targets[0].id == 'HELPER_FILES')
    helpers = ast.literal_eval(payload.value)
    for n in ('diagnose.py','verify_job.py','verify_pair.py','native_hooks.py','run_match.py'):
        helpers.pop(n,None)
    worker_names = ('binding.py','native_hooks.py','run_match.py','behavior_check.py','verify_job.py','verify_pair.py')
    for name in worker_names: helpers[name] = (HERE/name).read_text()
    jobs = [dict(job=n,requires=list(range(1,n)),run_prefix=f'nr1_p2_j{n:02d}_',cards=batch,
        notebook=f'kaggle_nb/notebooks/nr1_behavior_phase2_j{n:02d}.ipynb') for n,batch in enumerate((cards[:2],cards[2:]),1)]
    spec = dict(base)
    for key in ('plan_files_sha256',): spec.pop(key,None)
    spec.update(campaign_id='pending',jobs=jobs,phase=2,binding=binding,binding_sha256=sha(HERE/'binding.json'),
        planned_cards=8,planned_matches=8,planned_full_matches=8,planned_cold_prefix=0,
        preimplementation_commit='870be59',preregistration_commit='2559af4',max_parallel=1,
        primary='NR1 behavior only; no performance adoption',secondary=None,shadow_only=False,
        performance_samples_added=0,submitted=False,candidate_selected=False,
        status='implemented_pending_first_pair',seeds=sorted({c['seed'] for c in cards}),
        helpers_sha256={name:hashlib.sha256(content.encode()).hexdigest() for name,content in helpers.items()})
    spec['campaign_id']='nr1_behavior_'+hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()[:20]
    save(HERE/'campaign.json',spec)
    first = template.FIRST.replace("shadow_only=True", "shadow_only=False").replace('phase1_started_utc','phase2_started_utc')
    first = first.replace("save(OUT/'campaign.json',SPEC);", "save(OUT/'binding.json',SPEC['binding']); save(OUT/'campaign.json',SPEC);")
    first = first.replace('Phase1','Phase2').replace('通常/記録の同CPU対、行動変更なし。','元L50/NR1の同CPU対、標的だけを変更。')
    third = template.THIRD.replace('verify_pair.py','behavior_check.py').replace('同CPU中立性検査合格:','NR1動作対検査合格:')
    fourth = template.FOURTH.replace('phase1_receipt.json','phase2_receipt.json').replace('Phase1','Phase2')
    notebooks = {}
    for job in jobs:
        cells = [f'RECOVERY_GATES = {{}}\nSPEC = {spec!r}\nJOB = {job!r}\nHELPER_FILES = {helpers!r}\n'+first,
                 template.SECOND,third,fourth]
        for cell in cells: ast.parse(cell)
        notebook = dict(nbformat=4,nbformat_minor=5,metadata=first_nb['metadata'],cells=[dict(cell_type='code',
            id=f'cell-{i+1}',metadata={},execution_count=None,outputs=[],source=source) for i,source in enumerate(cells)])
        path = ROOT/job['notebook']; save(path,notebook); notebooks[job['notebook']] = sha(path)
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),binding_sha256=sha(HERE/'binding.json'),
        notebooks_sha256=notebooks,sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},
        planned_full_matches=8,native_execution_performed=False))
    print('NR1 Phase2: fixed 8 matches / 2 Notebooks; no POST/native/model load.')


if __name__ == '__main__': build()
