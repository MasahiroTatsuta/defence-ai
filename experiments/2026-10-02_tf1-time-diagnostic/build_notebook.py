"""Keep original candidate helpers; add only diagnostic timers and checks."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import zlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FRESH=ROOT/'experiments/2026-10-02_tf1-fresh'


def sha(data):return hashlib.sha256(data).hexdigest()
def read(p):return json.loads(p.read_text())


def build():
    subprocess.run(['git','cat-file','-e','f73f947^{commit}'],check=True,cwd=ROOT)
    failed=read(FRESH/'part1_failure_verification.json')
    assert failed['completed_matches_verified']==12 and failed['error_matches']==1 and failed['primary']=='not_evaluable'
    old=read(FRESH/'manifest.json')
    assert failed['plan_id']==old['plan_id']
    nb=read(ROOT/'kaggle_nb/notebooks/cpu_target_fallback_diagnostic.ipynb')
    codes=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
    values={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(codes[0]).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('SPEC','COMP_SPEC','HELPER_FILES','COMP_FILES')}
    core={**values['HELPER_FILES'],**values['COMP_FILES']}
    assert {n:sha(v.encode()) for n,v in core.items()}==old['helper_sha256']
    additions={n:(HERE/n).read_text() for n in ('timing_core.py','profile_validate.py','time_diag_verify.py')}
    helpers={**core,**additions}
    run=FRESH/'part1_recovered/files'/failed['run_id']
    dest=run/'matches/12_26100211_Red_BenchMark_A'
    inventory=read(FRESH/'part1_recovery_inventory.json')
    anchors=dict(rng_initial_sha256=sha((dest/'rng_initial.json').read_bytes()),streams={})
    for file in ('trace.jsonl.gz','decisions.jsonl.gz','fallback.jsonl.gz','weapon_pipeline.jsonl.gz'):
        source=dest/file
        name=str(source.relative_to(FRESH/'part1_recovered/files'))
        assert sha(source.read_bytes())==inventory[name]['sha256']
        decoder=zlib.decompressobj(16+zlib.MAX_WBITS);raw=decoder.decompress(source.read_bytes())
        assert not decoder.eof
        digest=hashlib.sha256();count=0
        for line in raw.splitlines(keepends=True):
            if not line.endswith(b'\n'):break
            row=json.loads(line)
            if file=='fallback.jsonl.gz':row={k:v for k,v in row.items() if k!='adapter_seconds'}
            digest.update(json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n')
            count+=1
        anchors['streams'][file]=dict(records=count,sha256=digest.hexdigest())
    spec=copy.deepcopy(values['COMP_SPEC'])
    runner=(HERE/'run_diagnostic.py').read_text()
    spec.update(experiment='tf1_time_diagnostic',revision=1,planned_matches=2,
        deadline_seconds=10800,match_timeout_seconds=1800,anchors={},auto_adopt=False,performance_samples_added=0,
        preimplementation_commit='f73f947',failure_plan_id=old['plan_id'],failed_run=failed['run_id'],
        source_failure_report_sha256=sha((FRESH/'part1_failure_verification.json').read_bytes()),
        core_helper_sha256=old['helper_sha256'],failed_prefix=anchors,
        schedule=[dict(phase='time_diagnostic',mode=mode,seed=26100211,color='Red',opponent='BenchMark',variant='A')
            for mode in ('profiled_full','baseline_full')],
        helper_sha256={n:sha(v.encode()) for n,v in helpers.items()},runner_sha256=sha(runner.encode()))
    spec.pop('plan_id')
    spec['plan_id']=sha(json.dumps(spec,sort_keys=True,ensure_ascii=False).encode())
    first=''.join(f'COMP_SPEC = {spec!r}\n' if line.startswith('COMP_SPEC = ')
        else f'COMP_FILES = {dict(values["COMP_FILES"],**additions)!r}\n' if line.startswith('COMP_FILES = ')
        else line for line in codes[0].splitlines(True))
    first=first.replace('cpu_tf1_diagnostic_','cpu_tf1_time_diag_').replace('planned_matches=16','planned_matches=2')
    first=first.replace('TF1実装診断の保存先:','試合時間診断の保存先:').replace('診断16試合・固定L50・学習なし','時間診断2試合・本評価加算0')
    generated=[first,codes[1],codes[2],runner]
    intro=(HERE/'DESIGN.md').read_text()
    cells=[dict(cell_type='markdown',metadata={},source=intro.splitlines(True))];markdown=intro
    for i,s in enumerate(generated,1):
        ast.parse(s)
        cells.append(dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=s.splitlines(True)))
        markdown+=f'\n## セル{i}\n\n```python\n{s.rstrip()}\n```\n'
    nb['cells']=cells
    stem=ROOT/'kaggle_nb/notebooks/cpu_tf1_time_diagnostic'
    stem.with_suffix('.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=1)+'\n')
    Path(str(stem)+'_cells.md').write_text(markdown)
    (HERE/'manifest.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n')
    print('診断2試合・本評価加算0、plan:',spec['plan_id'])
    return generated,spec,helpers


if __name__=='__main__':build()
