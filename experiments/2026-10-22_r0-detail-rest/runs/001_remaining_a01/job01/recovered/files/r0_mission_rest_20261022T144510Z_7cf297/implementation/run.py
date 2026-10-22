"""復元済みKaggle CPU向けの1対→残3対。POST/監視接続は別工程。"""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from contract import HERE, native_only, read, save, sha, verify_build, validate_allocation
from verify_neutrality import verify_pair


def inventory(root):
    root = Path(root)
    return {str(p.relative_to(root)): dict(bytes=p.stat().st_size, sha256=sha(p))
            for p in root.rglob('*') if p.is_file() and p != root / 'inventory.json'}


def verify_inventory(root):
    root = Path(root)
    if any(p.is_symlink() for p in root.rglob('*')) or inventory(root) != read(root / 'inventory.json'):
        raise ValueError('recovered inventory missing/changed/extra files')


def recovery_gate(receipt_path, root=HERE):
    """既存fetch/保存版監査から接続する契約。bool一つの自己申告では解放しない。"""
    gate = read(receipt_path)
    if gate.get('status') != 'api_and_all_files_verified' or gate.get('role') != 'mission_first_pair_recovery':
        raise ValueError('API/raw first-pair recovery gate required')
    if gate['plan_sha256'] != sha(Path(root) / 'plan.json') or gate['build_manifest_sha256'] != sha(Path(root) / 'build_manifest.json'):
        raise ValueError('first pair belongs to another implementation')
    raw = Path(gate['run_root'])
    if sha(raw / 'inventory.json') != gate['raw_inventory_sha256']:
        raise ValueError('first recovered raw inventory differs')
    verify_inventory(raw)
    audit = Path(gate['saved_version_audit_file'])
    if sha(audit) != gate['saved_version_audit_sha256']:
        raise ValueError('saved version audit hash differs')
    saved = read(audit)
    required = dict(status='passed', kaggle_saved_version_metadata_verified=True,
                    plan_sha256=gate['plan_sha256'], build_manifest_sha256=gate['build_manifest_sha256'],
                    kernel_ref=gate['kernel_ref'], version=gate['version'],
                    cpu_only=True, internet_enabled=False, raw_inventory_sha256=gate['raw_inventory_sha256'])
    if any(saved.get(k) != v for k, v in required.items()) or type(gate['version']) is not int or gate['version'] < 1:
        raise ValueError('saved metadata/code/raw binding incomplete')
    plan = verify_build(root)
    state = read(raw / 'state.json')
    if state['status'] != 'complete_pending_api_recovery' or state['stage'] != 'first_pair' or state['native_completed_matches'] != 2:
        raise ValueError('recovered first pair incomplete')
    report = verify_pair(*(raw / c['card_id'] for c in plan['cards'][:2]), root)
    if report['status'] != 'passed':
        raise ValueError('first recovered neutrality failed')
    return report


def run(base, output, stage, allocation_path, first_recovery=None):
    native_only()
    plan = verify_build()
    remaining_seconds = validate_allocation(read(allocation_path), stage, plan)
    if stage not in ('first_pair', 'remaining'):
        raise ValueError('stage must be explicit')
    groups = [plan['cards'][i:i + 2] for i in range(0, 8, 2)]
    if stage == 'remaining':
        if first_recovery is None:
            raise ValueError('first API/raw recovery not supplied')
        recovery_gate(first_recovery)
        groups = groups[1:]
    else:
        groups = groups[:1]
    base, output = Path(base).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError('fresh output required; preserve failed attempts')
    if shutil.disk_usage(output.parent).free < plan['min_free_bytes']:
        raise RuntimeError('free disk reserve unavailable')
    marker = HERE / 'execution_started.json'
    if marker.exists():
        if read(marker)['plan_sha256'] != sha(HERE / 'plan.json'):
            raise ValueError('plan changed after native allocation')
    else:
        save(marker, dict(plan_sha256=sha(HERE / 'plan.json'), build_manifest_sha256=sha(HERE / 'build_manifest.json')))
    output.mkdir()
    save(output / 'plan.json', plan)
    shutil.copyfile(HERE / 'build_manifest.json', output / 'build_manifest.json')
    runtime = HERE / 'build/runtime'
    sys.path.insert(0, str(runtime))
    from projection import materialize
    from cpu_runtime import run as child
    binding = read(HERE / 'binding.json')
    cap = len(groups) * 2 * plan['per_match_cap_bytes'] + 1024**2
    deadline = time.monotonic() + remaining_seconds
    state = dict(status='running', stage=stage, native_completed_matches=0, completed_pairs=[],
                 performance_samples_added=0, failure=None)
    save(output / 'state.json', state)
    try:
        for group in groups:
            if deadline - time.monotonic() < 2 * plan['per_match_seconds'] + 300:
                raise TimeoutError('full cold pair time reserve unavailable')
            paths = []
            for card in group:
                if sum(p.stat().st_size for p in output.rglob('*') if p.is_file()) > cap:
                    raise RuntimeError('compressed output lease exhausted')
                dest = output / card['card_id']; dest.mkdir()
                save(dest / 'card.json', card)
                with tempfile.TemporaryDirectory(prefix='mission_cold_') as temporary:
                    work = Path(temporary)
                    projected = materialize(base, work, card, binding)
                    if projected['PoolFocal'] != plan['selected_members']:
                        raise ValueError('fixed R0 package bytes differ')
                    if {p.name: sha(p) for p in (base / 'H4').iterdir() if p.is_file()} != read(HERE / 'plan.json')['h4_members']:
                        raise ValueError('fixed H4 package differs')
                    spec = dict(projection=projected, remaining_output_bytes=plan['uncompressed_match_cap_bytes'],
                                match_output_cap_bytes=plan['per_match_cap_bytes'], implementation_root=str(HERE),
                                plan_sha256=sha(HERE / 'plan.json'), base_repo=str(base))
                    save(dest / 'worker_spec.json', spec)
                    env = dict(os.environ, PYTHONHASHSEED=str(card['seed']), CUDA_VISIBLE_DEVICES='',
                        OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
                        PYTHONDONTWRITEBYTECODE='1', MPLBACKEND='Agg', POOL_SESSION=output.name,
                        PYTHONPATH=os.pathsep.join((str(work), str(HERE), str(runtime))))
                    child([sys.executable, '-B', str(runtime / 'pool_worker.py'), str(dest),
                           str(dest / 'card.json'), str(dest / 'worker_spec.json')],
                          dest / 'match.log', timeout=plan['per_match_seconds'], deadline=deadline, cwd=work, env=env)
                state['native_completed_matches'] += 1
                save(output / 'state.json', state)
                paths.append(dest)
            save(output / (group[0]['block_id'] + '_neutrality.json'), verify_pair(*paths))
            state['completed_pairs'].append(group[0]['block_id'])
            if sum(p.stat().st_size for p in output.rglob('*') if p.is_file()) > cap:
                raise RuntimeError('stage output lease exceeded')
        state['status'] = 'complete_pending_api_recovery'
    except BaseException as exc:
        state.update(status='failed', failure=type(exc).__name__ + ': ' + str(exc))
        raise
    finally:
        save(output / 'state.json', state)
        save(output / 'inventory.json', inventory(output))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-repo', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--stage', choices=['first_pair', 'remaining'], required=True)
    parser.add_argument('--first-recovery', type=Path)
    parser.add_argument('--allocation', type=Path, required=True)
    args = parser.parse_args()
    run(args.base_repo, args.out, args.stage, args.allocation, args.first_recovery)
