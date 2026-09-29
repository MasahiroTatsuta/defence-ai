"""重み照合、原本ログ、4セル/132戦fixture、失敗停止と対応SEを軽量検証。"""
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import shutil
import statistics
import sys
import tempfile
import time
import types
from unittest.mock import patch
import zipfile

from build_notebook import build, HERE, ROOT, ARCHIVE, INPUT_DIR, ZIP_NAME, constants
sys.path.append(str(ARCHIVE/'helpers'))
from artifacts import sha
from trace_io import save
from weight_inputs import prepare_weights, activate
from analyze_weights import analyze
from check_outputs import check_outputs, check_pair
from check_result import check_result


def reject(fn, *args):
    try:
        fn(*args)
    except (AssertionError, ValueError, RuntimeError, TimeoutError, KeyError, TypeError):
        return
    raise AssertionError('invalid case accepted')


def execute(code, ns):
    with contextlib.redirect_stdout(io.StringIO()):
        exec(code, ns)


def input_tests(tmp, spec, base):
    inputs = tmp/'input'; inputs.mkdir()
    shutil.copyfile(INPUT_DIR/ZIP_NAME, inputs/ZIP_NAME)
    assert prepare_weights(inputs, tmp/'zip_weights', spec)['kind'] == 'zip'
    with zipfile.ZipFile(inputs/ZIP_NAME) as archive:
        archive.extractall(inputs/'expanded')
    assert prepare_weights(inputs, tmp/'directory_weights', spec)['kind'] == 'directory'
    for name in ('zip_weights', 'directory_weights'):
        for meta in spec['weight_manifest']['candidates'].values():
            assert sha(tmp/name/meta['file']) == meta['sha256']
    # 名前だけ同じZIP、正しいmanifestだが破損した重み、誤った来歴を拒否。
    (inputs/ZIP_NAME).write_bytes(b'wrong archive')
    target = inputs/'expanded/weights/B42.pth'
    blob = target.read_bytes(); target.write_bytes(b'X'+blob[1:])
    reject(prepare_weights, inputs, tmp/'bad_bytes', spec)
    target.write_bytes(blob)
    manifest = inputs/'expanded/cpu_weights_manifest.json'
    good = manifest.read_text(); bad = json.loads(good); bad['candidates']['B42']['source_version'] = 1
    manifest.write_text(json.dumps(bad)); reject(prepare_weights, inputs, tmp/'bad_meta', spec)
    manifest.write_text(good)
    agent = tmp/'agent'
    with zipfile.ZipFile(ROOT/'submissions'/base['zip_name']) as archive:
        archive.extractall(agent)
    for candidate in ('B42', 'A26', 'L50'):
        files = activate(candidate, tmp/'zip_weights', agent, spec, base)
        assert all(sha(agent/n) == h for n,h in files.items())
        assert json.loads((agent/'checkpoint.json').read_text())['sha256'] == files['model.pth']
        if candidate == 'L50':
            assert files == base['agent_files'], 'baseline byte identity'
    (agent/'agent_config.json').write_text('{}')
    reject(activate, 'A26', tmp/'zip_weights', agent, spec, base)


def real_log_tests():
    for color in ('Red', 'Blue'):
        path = ARCHIVE/f'matches/A_26092604_{color}_0'
        row = dict(check_result(path, color), seed=26092604, variant='A')
        check_outputs(path, row)
        assert check_pair(path, ARCHIVE/f'matches/A_26092604_{color}_1')


def notebook_tests(tmp, codes, spec):
    prep = ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3/submission_runtime_bundle'
    inputs = tmp/'inputs'; bundle = inputs/'bundle'; bundle.mkdir(parents=True)
    for name in ('payload', 'helpers', 'bundle_manifest.json'):
        (bundle/name).symlink_to(prep/name)
    (bundle/'learner50_20260923_candidate.zip').symlink_to(ROOT/'submissions/learner50_20260923_candidate.zip')
    (inputs/ZIP_NAME).symlink_to(INPUT_DIR/ZIP_NAME)
    work = tmp/'work'; work.mkdir()
    first = codes[0].replace("Path('/kaggle/working')", f'Path({str(work)!r})').replace("'/kaggle/input'", repr(str(inputs)))
    runtime = types.ModuleType('runtime'); runtime.save = save; runtime.run = lambda *args, **kw: None
    with patch.dict(sys.modules, {'runtime': runtime}), patch('socket.create_connection', side_effect=OSError('fixture offline')):
        ns = {}; execute(first, ns)
    assert ns['state']['planned_matches'] == 132 and ns['DEADLINE']-ns['STARTED'] == 8*3600
    calls = []
    def fake(cmd, logfile, **kw):
        logfile.write_text('fixture only\n')
        assert kw['deadline'] == ns['DEADLINE']
        if cmd[1].endswith('restore_runtime.py') or cmd[1:3] == ['-m', 'pip']:
            return .1
        if cmd[1].endswith('check_runtime.py'):
            shutil.copyfile(ARCHIVE/'environment.json', cmd[2]); return .1
        dest = Path(cmd[2]); seed = int(cmd[3]); variant = cmd[4]; color = cmd[cmd.index('--color')+1]
        phase, opponent, _, _, candidate = dest.name.split('_')
        assert cmd[1].endswith('compare_validate.py') and variant == 'A'
        assert kw['timeout'] == 600 and kw['env']['PYTHONHASHSEED'] == str(seed)
        assert kw['env']['CUDA_VISIBLE_DEVICES'] == '' and kw['env']['PIP_NO_INDEX'] == '1'
        assert cmd[cmd.index('--time-out')+1] == '3.0' and cmd[cmd.index('--memory-limit')+1] == '7.5'
        assert cmd[cmd.index('--opponent-module-path')+1] == ('H4' if opponent == 'H4' else 'Agents/BenchMark')
        assert sha(ns['REPO']/'SubmissionAgent/model.pth') == spec['weight_manifest']['candidates'][candidate]['sha256']
        src = ARCHIVE/f'matches/A_26092604_{color}_0'
        shutil.copytree(src/'0', dest/'0')
        for name in ('metrics.json', 'trace_manifest.json', 'rng_initial.json', 'initial_config.json'):
            shutil.copyfile(src/name, dest/name)
        calls.append([phase, seed, color, opponent, candidate])
        return .1
    # 対戦のみfixture。実ログチェッカーとpair検査は別途原本で確認する。
    ns['run'] = fake
    execute(codes[1], ns); execute(codes[2], ns)
    with patch('check_outputs.check_outputs', lambda *args: {}):
        execute(codes[3], ns)
    assert calls == spec['schedule']
    assert ns['state']['status'] == 'weights_complete_pending_recovery'
    assert len(ns['state']['paired_checks']) == 44
    assert json.loads((ns['OUT']/'analysis.json').read_text())['status'] == 'complete_pending_recovery'
    saved = copy.deepcopy(ns['state'])
    reject(execute, codes[3], ns)
    for mode in ('smoke_error', 'evaluation_error', 'pair', 'budget', 'helper', 'weight', 'nan', 'time_limit'):
        ns['OUT'] = tmp/mode; ns['OUT'].mkdir()
        ns['state'] = dict(status='ready_to_evaluate', matches=[], error_matches=0, active_match=None)
        ns['DEADLINE'] = time.monotonic()+(1 if mode == 'budget' else 28800)
        original = (ns['HELPERS']/'analyze_weights.py').read_bytes()
        count = 0
        def failing(cmd, logfile, **kw):
            nonlocal count
            count += 1
            if (mode == 'smoke_error' and count == 2) or (mode == 'evaluation_error' and count == 13):
                raise RuntimeError('fixture battle failure')
            elapsed = fake(cmd, logfile, **kw); dest = Path(cmd[2])
            if mode == 'pair' and count == 3:
                (dest/'rng_initial.json').write_text('{}')
            if mode == 'helper':
                (ns['HELPERS']/'analyze_weights.py').write_text('tampered')
            if mode == 'weight':
                (ns['REPO']/'SubmissionAgent/model.pth').write_bytes(b'wrong')
            if mode == 'nan':
                p = dest/'0/validation_results.json'; value = json.loads(p.read_text())
                next(iter(value['details'].values()))['scores']['Red'] = float('nan'); save(p,value)
            if mode == 'time_limit':
                p = dest/'metrics.json'; value = json.loads(p.read_text())
                value['team_action_seconds'][cmd[cmd.index('--color')+1]][0] = 3.0; save(p,value)
            return elapsed
        ns['run'] = failing
        with patch('check_outputs.check_outputs', lambda *args: {}):
            reject(execute, codes[3], ns)
        expected = {'smoke_error': (1,1), 'evaluation_error': (12,1), 'pair': (3,0), 'budget': (0,0),
                    'helper': (0,1), 'weight': (0,1), 'nan': (0,1), 'time_limit': (0,1)}[mode]
        assert (len(ns['state']['matches']), ns['state']['error_matches']) == expected, mode
        assert ns['state']['status'] == 'failed'
        assert json.loads((ns['OUT']/'summary.json').read_text()) == ns['state']
        assert json.loads((ns['OUT']/'analysis.json').read_text())['primary'] == 'not_evaluable'
        (ns['HELPERS']/'analyze_weights.py').write_bytes(original)
    return saved


def stats_tests(state, spec):
    for row in state['matches']:
        index = row['seed'] % 10
        factor = {'L50': 0, 'A26': 1, 'B42': 2}[row['candidate']]
        row['score'] = .4 + .01*index + factor*(.1+.001*index)
    result = analyze(state, spec)
    assert result['selection_candidates'] == ['A26', 'B42'] and result['auto_adopt'] is False
    delta = result['comparisons']['A26_minus_L50']['H4']['delta']
    expected = [.1+.001*i for i in range(10)]
    assert delta['n'] == 10 and abs(delta['mean']-statistics.mean(expected)) < 1e-12
    assert abs(delta['se']-statistics.stdev(expected)/10**.5) < 1e-12
    changed = copy.deepcopy(state)
    for row in changed['matches']:
        if row['phase'] == 'smoke': row['score'] = .999
    assert analyze(changed, spec)['groups'] == result['groups']
    for mutation in ('missing', 'duplicate', 'nan', 'weight', 'pair', 'error', 'status'):
        bad = copy.deepcopy(state)
        if mutation == 'missing': bad['matches'].pop()
        if mutation == 'duplicate': bad['matches'].append(bad['matches'][0])
        if mutation == 'nan': bad['matches'][0]['score'] = float('nan')
        if mutation == 'weight': bad['matches'][0]['weight_sha256'] = 'wrong'
        if mutation == 'pair': bad['paired_checks'].pop()
        if mutation == 'error': bad['error_matches'] = 1
        if mutation == 'status': bad['status'] = 'failed'
        report = analyze(bad, spec)
        assert report['status'] == 'incomplete_not_for_selection' and not report['selection_candidates'], mutation
    adverse = copy.deepcopy(state)
    for row in adverse['matches']:
        if row['candidate'] != 'L50' and row['opponent'] == 'BenchMark': row['score'] -= .35
    assert not analyze(adverse, spec)['selection_candidates']


def main():
    codes, spec = build(); base = constants(codes[0])['SPEC']
    # 同じ入力からの再生成がZIP/Notebookを変えない。
    _, spec2 = build(); assert spec == spec2
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        input_tests(tmp, spec, base); real_log_tests()
        state = notebook_tests(tmp, codes, spec); stats_tests(state, spec)
    text = (ROOT/'kaggle_nb/notebooks/cpu_weight_comparison_cells.md').read_text()
    assert all('\n'+code.rstrip()+'\n```' in text for code in codes)
    assert not any(name in sys.modules for name in ('torch', 'ray', 'ASRCAISim1', 'tensorflow'))
    print('PASS: ZIP/directory/hash/provenance; baseline byte restoration; actual logs and pairs; 4 cells / 132 fixture matches; eight stop paths; seed-paired SE and invalid-result gates. No real simulator/torch/Ray loaded.')


if __name__ == '__main__':
    main()
