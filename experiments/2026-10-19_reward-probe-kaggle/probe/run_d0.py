"""Kaggle復元済みCPU環境でのD0段階実行。起動/API送信/再試行は行わない。"""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

from prepare import HERE, save, sha
from verify_neutrality import read, verify_pair


def run(base_repo, output, stage, recovery=None):
    if sys.platform != 'linux' or sys.version_info[:2] != (3, 10):
        raise RuntimeError('native D0 is Kaggle Linux Python3.10 only')
    plan, binding = read(HERE / 'plan.json'), read(HERE / 'binding.json')
    if sha(HERE / 'binding.json') != plan['reward_binding_sha256']:
        raise ValueError('plan/binding changed')
    runtime = HERE / 'runtime'
    for name, pin in binding['runtime_helpers'].items():
        if sha(runtime / name) != pin:
            raise ValueError('runtime helper changed')
    sys.path.insert(0, str(runtime))
    from pool_data import materialize
    from cpu_runtime import run as child
    binding['_file_sha256'] = sha(HERE / 'binding.json')
    groups = [plan['cards'][i:i+2] for i in range(0, 8, 2)]
    if stage == 'remaining':
        if recovery is None:
            raise ValueError('first-pair recovered independent audit required')
        receipt = read(recovery)
        if receipt.get('status') != 'passed' or receipt.get('role') != 'recovered_first_pair_audit' or receipt.get('binding_sha256') != binding['_file_sha256'] or receipt.get('kaggle_saved_version_metadata_verified') is not True:
            raise ValueError('first recovery gate not passed')
        groups = groups[1:]
    elif stage == 'first_pair':
        groups = groups[:1]
    else:
        raise ValueError('unknown stage')
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    state = dict(status='running', stage=stage, completed_pairs=[], native_completed_matches=0,
                 performance_samples_added=0, failure=None)
    deadline = time.monotonic() + plan['runtime_seconds']
    save(output / 'plan.json', plan)
    shutil.copy2(HERE / 'binding.json', output / 'binding.json')
    try:
        for group in groups:
            destinations = []
            for card in group:
                dest = output / card['card_id']
                dest.mkdir()
                save(dest / 'card.json', card)
                with tempfile.TemporaryDirectory(prefix='d0_cold_') as temp:
                    work = Path(temp)
                    # base runtimeから固定2ZIPを無変更展開したpackageを使う。
                    base = Path(base_repo).resolve()
                    for name, folder in [('C0', 'FinalL50'), ('H4', 'H4')]:
                        pins = plan['archives'][name]['members']
                        actual = {p.name: sha(p) for p in (base / folder).iterdir() if p.is_file()}
                        if actual != pins:
                            raise ValueError('base package differs from fixed ZIP: ' + name)
                    projection = materialize(base, work, card, dict(c0_members=plan['archives']['C0']['members']))
                    save(dest / 'worker_spec.json', dict(projection=projection, remaining_output_bytes=plan['per_match_cap_bytes'],
                         match_output_cap_bytes=plan['per_match_cap_bytes'], reward_binding_sha256=binding['_file_sha256']))
                    env = dict(os.environ, PYTHONHASHSEED=str(card['seed']), CUDA_VISIBLE_DEVICES='',
                               OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
                               PYTHONDONTWRITEBYTECODE='1', MPLBACKEND='Agg', POOL_SESSION=output.name,
                               PYTHONPATH=os.pathsep.join([str(work), str(base), str(HERE), str(runtime)]))
                    command = [sys.executable, '-B', str(HERE / 'd0_worker.py'), str(runtime), str(dest),
                               str(dest / 'card.json'), str(dest / 'worker_spec.json'), str(HERE / 'binding.json'), card['mode']]
                    child(command, dest / 'match.log', timeout=plan['per_match_seconds'], deadline=deadline, cwd=work, env=env)
                destinations.append(dest)
                state['native_completed_matches'] += 1
                save(output / 'state.json', state)
                if sum(p.stat().st_size for p in output.rglob('*') if p.is_file()) > plan['output_cap_bytes']:
                    raise RuntimeError('output cap exceeded; preserve originals and stop')
            report = verify_pair(*destinations, runtime, binding)
            save(output / (group[0]['block_id'] + '_pair.json'), report)
            state['completed_pairs'].append(group[0]['block_id'])
            save(output / 'state.json', state)
        state['status'] = 'complete_pending_recovery_audit'
    except BaseException as exc:
        state.update(status='failed', failure=type(exc).__name__ + ': ' + str(exc))
        raise
    finally:
        save(output / 'state.json', state)
        save(output / 'inventory.json', {str(p.relative_to(output)): dict(bytes=p.stat().st_size, sha256=sha(p))
             for p in output.rglob('*') if p.is_file() and p.name != 'inventory.json'})


def audit_first(root, output):
    """回収後の原票全SHAを照合し、最初1対を別途再検査して後続ゲートを作る。"""
    root, output = Path(root).resolve(), Path(output).resolve()
    state, plan, binding = read(root / 'state.json'), read(HERE / 'plan.json'), read(root / 'binding.json')
    if state['status'] != 'complete_pending_recovery_audit' or state['stage'] != 'first_pair' or state['native_completed_matches'] != 2:
        raise ValueError('first native pair incomplete')
    inventory = read(root / 'inventory.json')
    if set(inventory) != {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p.name != 'inventory.json'}:
        raise ValueError('recovered inventory file set mismatch')
    for name, pin in inventory.items():
        path = root / name
        if path.stat().st_size != pin['bytes'] or sha(path) != pin['sha256']:
            raise ValueError('recovered original changed: ' + name)
    binding['_file_sha256'] = sha(root / 'binding.json')
    if binding['_file_sha256'] != plan['reward_binding_sha256']:
        raise ValueError('recovered binding differs')
    cards = plan['cards'][:2]
    report = verify_pair(*(root / c['card_id'] for c in cards), HERE / 'runtime', binding)
    report.update(role='recovered_first_pair_audit', binding_sha256=binding['_file_sha256'],
                  raw_inventory_sha256=sha(root / 'inventory.json'), raw_files_checked=len(inventory),
                  kaggle_saved_version_metadata_verified=False)
    if output.exists() or root in output.parents:
        raise ValueError('audit must be a fresh file outside immutable originals')
    save(output, report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('run')
    p.add_argument('--base-repo', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--stage', choices=['first_pair', 'remaining'], required=True)
    p.add_argument('--first-recovery', type=Path)
    p = sub.add_parser('audit-first')
    p.add_argument('--raw', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'run':
        run(args.base_repo, args.out, args.stage, args.first_recovery)
    else:
        audit_first(args.raw, args.out)
