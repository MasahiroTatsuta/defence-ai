"""対策候補の全経路確認を根拠に、比較82件引継ぎ＋50件再開を生成。"""
import ast
import copy
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OLD=ROOT/'experiments/2026-09-30_cpu-startup-diagnostics'
REPLAY=ROOT/'experiments/2026-09-30_cpu-startup-replay'
OLD_RUN='cpu_weights_resume_20260929T124741Z_beb663'
REPLAY_RUN='cpu_startup_replay_20260930T014731Z_5cb2d8'
ARCHIVE=OLD/'recovered'/OLD_RUN
REPLAY_ARCHIVE=REPLAY/'recovered'/REPLAY_RUN


def read(p):return json.loads(Path(p).read_text())
def digest(data):return hashlib.sha256(data).hexdigest()


def build():
    nb=read(ROOT/'kaggle_nb/notebooks/cpu_startup_replay.ipynb')
    codes=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
    values={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(codes[0]).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('SPEC','COMP_SPEC','COMP_FILES','HELPER_FILES','REPLAY_SPEC')}
    spec=copy.deepcopy(read(ARCHIVE/'comparison_spec.json'));spec.pop('resume')
    helpers=dict(values['COMP_FILES'])
    for name in ('resume_verified.py','analyze_resume.py'):helpers[name]=(HERE/name).read_text()
    helper_sha={n:digest(v.encode()) for n,v in {**values['HELPER_FILES'],**helpers}.items()}
    sources={}
    for key,folder,run,kernel in [('old',OLD,OLD_RUN,'defence-ai9'),('replay',REPLAY,REPLAY_RUN,'defence-ai10')]:
        inventory=read(folder/'recovery_inventory.json')
        pins={n:v['sha256'] for n,v in inventory.items()
            if not n.startswith('@api/') and Path(n).suffix not in ('.zip','.pth','.pyc')}
        sources[key]=dict(kernel='masahirotatsuta/'+kernel,version=2,run_id=run,files=pins)
    previous_spec=read(ARCHIVE/'resume_source_spec.json')
    previous_run=read(ARCHIVE/'summary.json')['previous_run']
    origins={
        'original33':dict(kernel='masahirotatsuta/defence-ai8',version=2,run_id=previous_run,helper_sha256=previous_spec['helper_sha256']),
        'original48':dict(kernel='masahirotatsuta/defence-ai9',version=2,run_id=OLD_RUN,helper_sha256=spec['helper_sha256']),
        'replay_new1':dict(kernel='masahirotatsuta/defence-ai10',version=2,run_id=REPLAY_RUN,helper_sha256=values['COMP_SPEC']['helper_sha256']),
        'current':dict(kernel=None,version=None,run_id=None,helper_sha256=helper_sha)}
    spec.update(revision=1,experiment='cpu_weight_resume50',planned_matches=132,planned_new_matches=50,
        deadline_seconds=6*3600,match_timeout_seconds=600,sources=sources,origins=origins,
        agent_text=values['REPLAY_SPEC']['agent_text'],agent_sha256=values['REPLAY_SPEC']['agent_sha256'],
        helper_sha256=helper_sha,change='Verified old 81 plus recovered new 1, with per-row origin and initialization code version')
    assert len(spec['schedule'])==132 and len(spec['schedule'][82:])==50
    completed=read(REPLAY/'recovery_report.json');assert completed['unique_completed_cards_across_runs']==82
    remaining=[f'{p}_{o}_{s}_{c}_{w}' for p,s,c,o,w in spec['schedule'][82:]]
    assert sorted(remaining)==completed['remaining_card_names']
    assert helpers['compare_validate.py']==(REPLAY_ARCHIVE/'helpers/compare_validate.py').read_text()
    lines=[]
    for line in codes[0].splitlines(True):
        if line.startswith('REPLAY_SPEC = ') or line.startswith('save(OUT/"replay_spec.json"'):continue
        if line.startswith('COMP_SPEC = '):line=f'COMP_SPEC = {spec!r}\n'
        if line.startswith('COMP_FILES = '):line=f'COMP_FILES = {helpers!r}\n'
        lines.append(line)
    first=''.join(lines).replace('STARTED+3*3600','STARTED+6*3600').replace("('cpu_startup_replay_'","('cpu_weights_resume50_'")
    first=first.replace('planned_matches=13)','planned_matches=132)')
    first=first.replace("'CPU完走・再現確認の保存先:'","'CPU比較再開の保存先:'").replace("'予定: 再現12戦＋前回失敗1戦'","'予定: 引継ぎ82戦＋新規50戦'")
    codes=[first,codes[1],codes[2],(HERE/'run_remaining.py').read_text()]
    intro=(HERE/'plan.md').read_text();markdown=intro
    cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))]
    for i,code in enumerate(codes,1):
        ast.parse(code);cells.append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True)))
        markdown+=f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    data=json.dumps(dict(nbformat=4,nbformat_minor=4,metadata=nb['metadata'],cells=cells),ensure_ascii=False,indent=1)+'\n'
    assert len(data.encode())<1000000
    (ROOT/'kaggle_nb/notebooks/cpu_weight_resume50.ipynb').write_text(data)
    (ROOT/'kaggle_nb/notebooks/cpu_weight_resume50_cells.md').write_text(markdown)
    (HERE/'manifest.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n')
    print('CPU比較再開Notebook:',len(data.encode()),'bytes / inherited 82 + new 50',flush=True)
    return codes,spec


if __name__=='__main__':build()
