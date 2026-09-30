"""成功済み12カードと前回タイムアウト1カードのCPU完走確認Notebook。"""
import ast
import copy
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PREVIOUS=ROOT/'experiments/2026-09-30_cpu-startup-diagnostics'
RUN_ID='cpu_weights_resume_20260929T124741Z_beb663'
ARCHIVE=PREVIOUS/'recovered'/RUN_ID


def read(p):return json.loads(Path(p).read_text())
def digest(data):return hashlib.sha256(data).hexdigest()


def build():
    nb=read(ROOT/'kaggle_nb/notebooks/cpu_startup_diagnostics.ipynb')
    codes=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
    values={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(codes[0]).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('SPEC','COMP_SPEC','COMP_FILES','HELPER_FILES','DIAG_SPEC')}
    spec=copy.deepcopy(values['COMP_SPEC']);helpers=dict(values['COMP_FILES']);diag=values['DIAG_SPEC']
    helpers.pop('first_action_probe.py')
    for name in ('cold_action_timing.py','replay_inputs.py','full_replay_check.py'):helpers[name]=(HERE/name).read_text()
    validator=helpers['compare_validate.py']
    validator=validator.replace('from action_timing import ActionTiming','from cold_action_timing import ColdActionTiming')
    validator=validator.replace('timing = ActionTiming(original_action, fight.TimeoutError)',
        "timing = ColdActionTiming(original_action, fight.TimeoutError, sys.argv[sys.argv.index('--color')+1])")
    validator=validator.replace('        completed = True','        assert timing.cold_model_verified\n        completed = True')
    validator=validator.replace('includes_first_model_load=True,recording_seconds=recorder.seconds,',
        'includes_first_model_load=True,cold_model_verified=timing.cold_model_verified,recording_seconds=recorder.seconds,')
    ast.parse(validator);helpers['compare_validate.py']=validator
    old=read(ARCHIVE/'summary.json');assert len(old['matches'])==81
    cards=[dict(name=Path(r['directory']).name,kind='replay',**{k:r[k] for k in ('seed','color','opponent','candidate')})
        for r in old['matches'] if r['phase']=='evaluation' and r['seed']==26092914]
    assert len(cards)==12 and len({(c['candidate'],c['color'],c['opponent']) for c in cards})==12
    cards.append(dict(name='evaluation_BenchMark_26092915_Blue_L50',kind='previous_timeout',
        seed=26092915,color='Blue',opponent='BenchMark',candidate='L50'))
    inventory=read(PREVIOUS/'recovery_inventory.json')
    prefixes=tuple('matches/'+c['name']+'/' for c in cards)
    refs={n:v['sha256'] for n,v in inventory.items() if n.startswith(prefixes) or n in ('summary.json','comparison_spec.json')}
    original,candidate=(diag['agent_text'][k] for k in ('original','eager_dependency'))
    tree=ast.parse(candidate);removed=[n for n in tree.body if isinstance(n,ast.ImportFrom) and n.module=='torch.fx.experimental.symbolic_shapes']
    assert len(removed)==1;tree.body.remove(removed[0]);assert ast.dump(tree)==ast.dump(ast.parse(original))
    replay=dict(revision=1,source_kernel='masahirotatsuta/defence-ai9',source_version=2,source_run=RUN_ID,
        source_summary_sha256=inventory['summary.json']['sha256'],reference_files=refs,schedule=cards,
        agent_text=diag['agent_text'],agent_sha256=diag['agent_sha256'],planned_matches=13,planned_replays=12,
        auto_adopt=False,original_comparison_matches=81,remaining_original_comparison_matches=51)
    spec.update(experiment='cpu_startup_full_replays',planned_matches=13,deadline_seconds=3*3600,
        match_timeout_seconds=600,change='Full-match verification of the measured eager dependency candidate',
        helper_sha256={n:digest(v.encode()) for n,v in {**values['HELPER_FILES'],**helpers}.items()})
    lines=[]
    for line in codes[0].splitlines(True):
        if line.startswith('DIAG_SPEC = ') or line.startswith('save(OUT/"diagnostic_spec.json"'):continue
        if line.startswith('COMP_SPEC = '):line=f'COMP_SPEC = {spec!r}\n'
        if line.startswith('COMP_FILES = '):line=f'COMP_FILES = {helpers!r}\n'
        lines.append(line)
    first=''.join(lines).replace('STARTED+3600','STARTED+3*3600').replace("('cpu_startup_'","('cpu_startup_replay_'")
    first=first.replace('planned_matches=0, planned_trials=28','planned_matches=13')
    first=first.replace("'CPU初回行動診断の保存先:'","'CPU完走・再現確認の保存先:'").replace("'予定: 28回 / 完走対戦数: 0'","'予定: 再現12戦＋前回失敗1戦'")
    first+=f'\nREPLAY_SPEC = {replay!r}\nsave(OUT/"replay_spec.json",REPLAY_SPEC)\n'
    codes=[first,codes[1],codes[2],(HERE/'run_replays.py').read_text()]
    intro=(HERE/'plan.md').read_text();markdown=intro
    cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))]
    for i,code in enumerate(codes,1):
        ast.parse(code);cells.append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        markdown+=f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    data=json.dumps(dict(nbformat=4,nbformat_minor=4,metadata=nb['metadata'],cells=cells),ensure_ascii=False,indent=1)+'\n'
    assert len(data.encode())<1000000
    (ROOT/'kaggle_nb/notebooks/cpu_startup_replay.ipynb').write_text(data)
    (ROOT/'kaggle_nb/notebooks/cpu_startup_replay_cells.md').write_text(markdown)
    (HERE/'manifest.json').write_text(json.dumps(replay,ensure_ascii=False,indent=2)+'\n')
    print('CPU完走・再現Notebook:',len(data.encode()),'bytes; 12 replays + 1 previous timeout')
    return codes,spec,replay


if __name__=='__main__':build()
