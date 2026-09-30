"""回収後の全出力4ディレクトリを再検査して集計。API版照合/ダウンロードはfetch_kernel.pyで別途行う。"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from fresh_analysis import analyze, expected_agent, validate_part

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# Outputに同梱されたPythonは実行せず、回収照合済みのローカル検査器を使う。
HELPERS = ROOT/'experiments/2026-09-30_cpu-weight-resume50/recovered/cpu_weights_resume50_20260930T030335Z_65c3d7/helpers'
sys.path.append(str(HELPERS))
from check_result import check_result
from check_outputs import check_outputs, check_pair


def read(p): return json.loads(Path(p).read_text())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def verify_part(folder, spec):
    folder = Path(folder)
    state = read(folder/'summary.json')
    rows = validate_part(state, spec)
    assert folder.name == state['run_id'] and read(folder/'comparison_spec.json') == spec
    assert state['zip_sha256'] == spec['base_spec']['zip_sha256']
    for n, h in spec['helper_sha256'].items(): assert sha(folder/'helpers'/n) == h, n
    for n, h in spec['base_spec']['base_files'].items(): assert sha(folder/'payload'/n) == h, n
    assert sha(folder/spec['base_spec']['zip_name']) == spec['base_spec']['zip_sha256']
    assert read(folder/'weights_input/cpu_weights_manifest.json') == spec['weight_manifest']
    for meta in spec['weight_manifest']['candidates'].values():
        assert sha(folder/'weights_input'/meta['file']) == meta['sha256']
    env = read(folder/'environment.json')
    assert state['environment'] == env and env['status'] == 'passed_with_known_metadata_conflicts'
    assert env['cuda_visible'] is False
    assert env['versions'] == read(HELPERS.parent/'environment.json')['versions']
    pairs = {}
    for row in rows:
        dest = folder/row['directory']
        files = {str(p.relative_to(dest)): sha(p) for p in sorted(dest.rglob('*')) if p.is_file()}
        assert files == row['provenance']['files_sha256'], row['directory']
        assert read(dest/'agent_manifest.json') == expected_agent(spec, row['candidate'])
        assert (dest/'active_checkpoint.json').read_text() == spec['checkpoint_text'][row['candidate']]
        checked = check_result(dest, row['color'])
        checked.update(check_outputs(dest, row))
        for key, value in checked.items(): assert row[key] == value, (row['directory'], key)
        metrics = read(dest/'metrics.json')
        assert metrics['cold_model_verified'] is True and metrics['includes_first_model_load'] is True
        key = tuple(row[k] for k in ('phase', 'seed', 'color', 'opponent'))
        pairs.setdefault(key, {})[row['candidate']] = dest
    for paths in pairs.values(): assert check_pair(paths['L50'], paths['B42'])
    last = rows[-1]['candidate']
    for n, h in expected_agent(spec, last).items(): assert sha(folder/'payload/eval/SubmissionAgent'/n) == h, n
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', nargs=4, type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    spec = read(HERE/'manifest.json')
    states = [verify_part(p, spec) for p in args.runs]
    report = analyze(states, spec, recovered=True)
    assert report['status'] == 'complete_recovered', report
    # 上書き禁止。途中失敗なら成功レポートを作らない。
    with args.output.open('x') as stream:
        stream.write(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print(report['primary'], report['selection_candidates'])


if __name__ == '__main__': main()
