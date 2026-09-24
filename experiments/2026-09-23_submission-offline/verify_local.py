"""ZIP・アーカイブの実検査と8セル連結fixture。推論/学習/依存インストールはしない。"""
import contextlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import time
from unittest.mock import patch, MagicMock
import zipfile

import artifacts
from artifacts import check_zip, extract_zip, make_zip, sha
from build_notebooks import build, SOURCE, ROOT
from check_runtime import check_dependencies


def execute(code, ns):
    with contextlib.redirect_stdout(io.StringIO()):
        exec(code, ns)


def reject(function, *args):
    try:
        function(*args)
    except (AssertionError, FileNotFoundError, ValueError, tarfile.FilterError):
        return
    raise AssertionError('invalid input accepted')


def main():
    spec, prepare, offline = build()
    valid_conflicts = ('tensorflow 2.13.0 has requirement numpy<=1.24.3,>=1.22, but you have numpy 1.26.4.\n'
        'tensorflow 2.13.0 has requirement typing-extensions<4.6.0,>=3.6.6, but you have typing-extensions 4.15.0.\n')
    for text, valid in [(valid_conflicts, True), (valid_conflicts+'unexpected conflict\n', False),
                        (valid_conflicts.splitlines()[0]+'\n', False), (valid_conflicts.replace('1.26.4.', '2.0.0.'), False)]:
        with patch('check_runtime.subprocess.run', return_value=subprocess.CompletedProcess([], 1, text, '')):
            if valid:
                assert len(check_dependencies()) == 2
            else:
                reject(check_dependencies)
    with patch('artifacts.socket.create_connection', side_effect=OSError('fixture')):
        assert artifacts.probe_offline()['requires_saved_metadata_internet_off']
    with patch('artifacts.socket.create_connection', return_value=MagicMock()):
        reject(artifacts.probe_offline)
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        inputs, work = root/'input', root/'work'
        inputs.mkdir(); work.mkdir()
        (inputs/SOURCE.name).symlink_to(SOURCE, target_is_directory=True)
        (inputs/'alias').symlink_to(SOURCE, target_is_directory=True)
        (inputs/'loop').symlink_to(inputs, target_is_directory=True)
        def first(code, source_inputs):
            return code.replace("Path('/kaggle/working')", f'Path({str(work)!r})').replace(
                "find_inputs('/kaggle/input',", f'find_inputs({str(source_inputs)!r},')
        ns = {}
        execute(first(prepare[0], inputs), ns)
        assert ns['state']['status'] == 'zip_prepared'
        assert sha(ns['ZIP']) == spec['zip_sha256']
        assert not (ns['REPO']/'CpuCheckpoint').exists()
        assert len(spec['agent_files']) == 12
        zip_copy = root/'again.zip'
        make_zip(SOURCE/'payload/eval/CpuCheckpoint', spec['agent_files'], zip_copy)
        assert zip_copy.read_bytes() == ns['ZIP'].read_bytes()
        bad_agent = root/'bad_agent'
        bad_agent.mkdir()
        for path in (SOURCE/'payload/eval/CpuCheckpoint').iterdir():
            if path.is_file() and path.name != 'model.pth':
                (bad_agent/path.name).symlink_to(path)
        reject(make_zip, bad_agent, spec['agent_files'], root/'missing_weight.zip')
        (bad_agent/'model.pth').write_bytes(b'wrong weight')
        reject(make_zip, bad_agent, spec['agent_files'], root/'wrong_weight.zip')
        for name in spec['agent_files']:
            if name.endswith('.py'):
                compile((ns['REPO']/'SubmissionAgent'/name).read_text(), name, 'exec')
        broken_zip = root/'broken.zip'
        shutil.copy2(zip_copy, broken_zip)
        with zipfile.ZipFile(broken_zip, 'a') as archive:
            archive.writestr('../escape.py', 'wrong')
        reject(check_zip, broken_zip, spec['agent_files'])
        reject(extract_zip, zip_copy, root/'wronghash', spec['agent_files'], '0'*64)
        fake_venv = root/'defence_submission_venv310'
        ns['VENV'] = fake_venv
        commands = []
        fixture_environment = dict(status='passed_with_known_metadata_conflicts', fixture=True)
        fingerprint = dict(fixture=True)
        ns['system_fingerprint'] = lambda: fingerprint
        def fake_run(command, logfile, **kwargs):
            commands.append(command)
            assert kwargs['deadline'] == ns['DEADLINE']
            assert kwargs['env']['MPLBACKEND'] == 'Agg'
            logfile.write_text('fixture only\n')
            if command[1:3] == ['-m', 'virtualenv']:
                (fake_venv/'bin').mkdir(parents=True)
                (fake_venv/'bin/python').write_text('fixture python, never execute')
                (fake_venv/'lib').mkdir()
                (fake_venv/'lib/data.txt').write_text('fixture library')
                (fake_venv/'lib64').symlink_to('lib', target_is_directory=True)
            elif command[1].endswith('check_runtime.py'):
                Path(command[2]).write_text(json.dumps(fixture_environment))
            elif command[1].endswith('pack_runtime.py'):
                with patch.object(artifacts, 'VENV', fake_venv):
                    artifacts.pack_runtime(Path(command[2]))
            return 0.1
        ns['run'] = fake_run
        ns['select_distribution'] = lambda *args: ROOT/'dist/linux'
        execute(prepare[1].replace("assert Path('/usr/bin/python3.10').is_file()", 'assert True'), ns)
        execute(prepare[2], ns)
        execute(prepare[3], ns)
        assert ns['state']['status'] == 'bundle_ready'
        assert any('tensorflow==2.13.0' in c for c in commands)
        assert any('torch==2.7.0+cpu' in c for c in commands)
        bundle = ns['OUT']/'submission_runtime_bundle'
        assert not (bundle/'payload/eval/SubmissionAgent').exists()
        # 実tarを新しい空の場所へ復元。runtimeとOS指紋が不一致なら拒否。
        shutil.rmtree(fake_venv)
        with patch.object(artifacts, 'VENV', fake_venv), patch.object(artifacts, 'system_fingerprint', return_value=fingerprint):
            metadata = json.loads((bundle/'bundle_manifest.json').read_text())
            reject(artifacts.unpack_runtime, bundle/'runtime.tar.gz', '0'*64, fingerprint)
            reject(artifacts.unpack_runtime, bundle/'runtime.tar.gz', metadata['runtime_sha256'], {'wrong': True})
            evil = root/'escape.tar.gz'
            with tarfile.open(evil, 'w:gz') as archive:
                info = tarfile.TarInfo(fake_venv.name+'/lib')
                info.type = tarfile.SYMTYPE; info.linkname = '../../outside'
                archive.addfile(info)
            reject(artifacts.unpack_runtime, evil, sha(evil), fingerprint)
        offline_inputs = root/'offline_input'
        offline_inputs.mkdir()
        (offline_inputs/'runtime').symlink_to(bundle, target_is_directory=True)
        off = {}
        with patch.object(artifacts, 'probe_offline', return_value={'requires_saved_metadata_internet_off': True}):
            execute(first(offline[0], offline_inputs), off)
        off['VENV'] = fake_venv
        offline_commands = []
        def offline_run(command, logfile, **kwargs):
            offline_commands.append(command)
            assert kwargs['deadline'] == off['DEADLINE']
            if 'env' in kwargs:
                assert kwargs['env']['MPLBACKEND'] == 'Agg'
            logfile.write_text('fixture only\n')
            if command[1].endswith('restore_runtime.py'):
                with patch.object(artifacts, 'VENV', fake_venv), patch.object(artifacts, 'system_fingerprint', return_value=fingerprint):
                    artifacts.unpack_runtime(command[2], metadata['runtime_sha256'], fingerprint)
            elif command[1].endswith('check_runtime.py'):
                Path(command[2]).write_text(json.dumps(fixture_environment))
            elif command[1].endswith('validate_instrumented.py'):
                assert kwargs['timeout'] == 600
                assert command[command.index('--time-out')+1] == '3.0'
                assert command[command.index('--memory-limit')+1] == '7.5'
                assert command[command.index('--myagent-module-path')+1] == 'SubmissionAgent'
                repeat, opponent, color = logfile.parent.name.split('_')
                source = SOURCE/'matches'/f'{repeat}_CpuCheckpoint_{opponent}_{color}'
                shutil.copytree(source/'0', logfile.parent/'0')
                shutil.copy2(source/'metrics.json', logfile.parent/'metrics.json')
                shutil.copy2(source/'match.log', logfile)
            return 0.1
        off['run'] = offline_run
        execute(offline[1], off)
        assert (fake_venv/'lib64/data.txt').read_text() == 'fixture library'
        execute(offline[2], off)
        execute(offline[3], off)
        assert off['state']['status'] == 'passed_pending_metadata_verification'
        assert len(off['state']['matches']) == 8 and off['state']['error_matches'] == 0
        assert not any('install' in c for c in offline_commands)
        assert not any('train' in c for c in commands+offline_commands)
        # 途中例外時の原本保持。Notebook・Agent自体は変更しない。
        off['state'].update(status='ready_to_evaluate', matches=[], error_matches=0, active_match=None)
        off['OUT'] = root/'failure'; off['OUT'].mkdir()
        def failing(*args, **kwargs):
            if len(off['state']['matches']) == 1:
                raise TimeoutError('fixture timeout')
            return offline_run(*args, **kwargs)
        off['run'] = failing
        try:
            execute(offline[3], off)
            raise AssertionError('failure swallowed')
        except TimeoutError:
            pass
        assert off['state']['status'] == 'failed' and len(off['state']['matches']) == 1
        assert off['state']['error_matches'] == 1
        # Input欠落・ZIP破損は準備段階で失敗。重み代替や旧Agentの利用はしない。
        empty = root/'empty'; empty.mkdir()
        reject(execute, first(prepare[0], empty), {})
        reject(execute, first(offline[0], empty), {})
        corrupt = root/'corrupt'; shutil.copytree(bundle, corrupt)
        (corrupt/spec['zip_name']).write_bytes(b'broken zip')
        with patch.object(artifacts, 'probe_offline', return_value={'requires_saved_metadata_internet_off': True}):
            reject(execute, first(offline[0], corrupt), {})
        off['state'].update(status='ready_to_evaluate', matches=[], error_matches=0, active_match=None)
        off['DEADLINE'] = time.monotonic()+60
        off['OUT'] = root/'deadline'; off['OUT'].mkdir()
        try:
            execute(offline[3], off)
            raise AssertionError('deadline swallowed')
        except TimeoutError:
            pass
        assert off['state']['status'] == 'failed' and not off['state']['matches']
    for name, codes in [('submission_runtime_prepare', prepare), ('submission_offline_check', offline)]:
        path = ROOT/'kaggle_nb/notebooks'/name
        assert path.with_suffix('.ipynb').stat().st_size < 1_000_000
        markdown = path.with_name(name+'_cells.md').read_text()
        assert all(f'```python\n{code.rstrip()}\n```' in markdown for code in codes)
    print('PASS: exact ZIP/12 files/Desktop, archive roundtrip/escape rejection, dependency gate, input failures, 8-cell fixture, 8 balanced matches, partial failure/deadline retention; no torch/Ray/simulator started')


if __name__ == '__main__':
    # 保存版1の原因と同じホスト環境変数を与えても、全venv子プロセスで上書きする。
    with patch.dict('os.environ', {'MPLBACKEND': 'module://matplotlib_inline.backend_inline'}):
        main()
