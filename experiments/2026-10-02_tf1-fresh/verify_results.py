"""Recheck each part using frozen diagnostics, then analyze all four recovered parts."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from fresh_analysis import analyze, expected_agent, validate_part

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DIAG=ROOT/'experiments/2026-10-02_target-fallback-implementation'
FROZEN=DIAG/'recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798/helpers'


def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_part(run,spec):
    run=Path(run)
    state=read(run/'summary.json')
    rows=validate_part(state,spec)
    assert run.name==state['run_id'] and read(run/'comparison_spec.json')==spec
    assert state['zip_sha256']==spec['base_spec']['zip_sha256']
    for n,h in spec['helper_sha256'].items():
        assert sha(FROZEN/n)==h and sha(run/'helpers'/n)==h,n
    if str(FROZEN) not in sys.path:sys.path.append(str(FROZEN))
    from fallback_verify import check_match, pair_check
    from check_result import check_result
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n)==h,n
    assert sha(run/spec['base_spec']['zip_name'])==spec['base_spec']['zip_sha256']
    assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
    for item in spec['weight_manifest']['candidates'].values():
        path=run/'weights_input'/item['file']
        assert sha(path)==item['sha256'] and path.stat().st_size==item['bytes']
    env=read(run/'environment.json')
    assert env==state['environment'] and env==read(FROZEN.parent/'environment.json')
    for row in rows:
        dest=run/row['directory']
        assert read(dest/'agent_manifest.json')==expected_agent(spec)
        assert (dest/'active_checkpoint.json').read_text()==spec['checkpoint_text']['L50']
        checked=dict(check_result(dest,row['color']),**check_match(dest,row,None))
        assert all(row[k]==v for k,v in checked.items()),row['directory']
        files={str(p.relative_to(dest)):sha(p) for p in dest.rglob('*') if p.is_file()}
        assert files==row['files_sha256'],row['directory']
    pairs=[]
    for a,b in zip(rows[::2],rows[1::2]):
        paths={r['variant']:run/r['directory'] for r in (a,b)}
        pairs.append(dict(seed=a['seed'],color=a['color'],opponent=a['opponent'],**pair_check(paths['A'],paths['TF1'])))
    assert pairs==state['pair_checks']
    for n,h in expected_agent(spec).items():assert sha(run/'payload/eval/SubmissionAgent'/n)==h,n
    return state


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs',nargs='+',type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    spec=read(HERE/'manifest.json')
    states=[verify_part(p,spec) for p in args.runs]
    assert len({s['part'] for s in states})==len(states)
    report=analyze(states,spec,recovered=True)
    report['verified_parts']=sorted(s['part'] for s in states)
    report['plan_id']=spec['plan_id']
    report['part_integrity']='passed'
    with args.output.open('x') as stream:stream.write(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
