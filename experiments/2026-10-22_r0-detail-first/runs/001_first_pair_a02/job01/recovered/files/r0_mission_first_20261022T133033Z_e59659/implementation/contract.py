"""診断専用の固定条件。標準ライブラリのみ。"""
import hashlib
import json
from pathlib import Path
import sys
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
MODES = ('baseline', 'detail')


def read(path):
    return json.loads(Path(path).read_bytes())


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.saving')
    tmp.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n')
    tmp.replace(path)


def native_only():
    if sys.platform != 'linux' or sys.version_info[:2] != (3, 10) or not Path('/kaggle/input').is_dir():
        raise RuntimeError('Kaggle Linux Python3.10 only; local ML/native execution forbidden')


def validate_card(card, plan):
    if card not in plan['cards'] or card['variant'] != 'R0' or card['stage'] != 'mission_diagnostic':
        raise ValueError('unbound diagnostic card')
    if card['measurement'] not in MODES or card['phase'] != 'diagnostic':
        raise ValueError('unknown measurement mode')


def verify_build(root=HERE):
    root = Path(root)
    manifest = read(root / 'build_manifest.json')
    for name, digest in manifest['files'].items():
        path = root / name
        if path.is_symlink() or not path.is_file() or sha(path) != digest:
            raise ValueError('implementation/binding changed: ' + name)
    runtime = root / 'build/runtime'
    if {p.name for p in runtime.iterdir() if p.is_file()} != set(manifest['runtime_files']):
        raise ValueError('unexpected or missing runtime file')
    return read(root / 'plan.json')


def verify_worker_inputs(dest, card_path, spec_path):
    """workerがNumPy/torchをimportする前に呼ぶ。"""
    native_only()
    spec, card = read(spec_path), read(card_path)
    root = Path(spec['implementation_root'])
    plan = verify_build(root)
    validate_card(card, plan)
    if spec['plan_sha256'] != sha(root / 'plan.json') or Path(dest).resolve() != Path(card_path).resolve().parent:
        raise ValueError('worker plan/destination mismatch')
    if not 0 < spec['match_output_cap_bytes'] <= plan['per_match_cap_bytes']:
        raise ValueError('worker output lease differs')
    for name, digest in plan['base_files'].items():
        if sha(Path(spec['base_repo']) / name) != digest:
            raise ValueError('base evaluation source changed: ' + name)
    for name in ('src', 'Agents', 'H4', 'validate.py', 'common'):
        if (Path.cwd() / name).resolve() != (Path(spec['base_repo']) / name).resolve():
            raise ValueError('worker source projection path differs')
    label = card['opponent'] if card['opponent'] in ('C0', 'A25', 'B26') else 'C0'
    binding = read(root / 'binding.json')
    if spec['projection'] != {'PoolFocal': plan['selected_members'], 'PoolOpponent': binding['packages'][label]['members']}:
        raise ValueError('worker selected different weights')
    return plan


def validate_allocation(allocation, stage, plan, root=HERE, now=None):
    """接続時に実残量/稼働予約から生成する。実装段階では予約票を作らない。"""
    now = now or datetime.now(timezone.utc)
    if allocation.get('status') != 'reserved' or allocation.get('stage') != stage or stage not in ('first_pair', 'remaining'):
        raise ValueError('live stage reservation required')
    if allocation['plan_sha256'] != sha(Path(root) / 'plan.json') or allocation['build_manifest_sha256'] != sha(Path(root) / 'build_manifest.json'):
        raise ValueError('reservation belongs to another build')
    names = ('retained_bytes', 'stage_all_raw_lease_bytes', 'other_active_reservations_bytes', 'retry_reserved_bytes')
    if any(type(allocation[k]) is not int or allocation[k] < 0 for k in names):
        raise ValueError('invalid resource reservation counts')
    required = (2 if stage == 'first_pair' else 6) * plan['per_match_cap_bytes'] + 1024**2
    future = 6 * plan['per_match_cap_bytes'] + 1024**2 if stage == 'first_pair' else 0
    if allocation['retained_bytes'] < plan['baseline_retained_bytes'] or allocation['stage_all_raw_lease_bytes'] < required or allocation['retry_reserved_bytes'] < required or allocation['other_active_reservations_bytes'] < future:
        raise ValueError('raw/continuation/reupload reservation insufficient')
    total = sum(allocation[k] for k in names)
    if allocation['total_reserved_bytes'] != total or total > plan['total_output_cap_bytes']:
        raise ValueError('whole campaign output cap exceeded')
    deadline = datetime.fromisoformat(allocation['deadline_utc'])
    remaining = (deadline - now).total_seconds()
    if remaining < (2 if stage == 'first_pair' else 6) * plan['per_match_seconds'] + 300:
        raise ValueError('full stage time reservation unavailable')
    return min(remaining, plan['runtime_seconds'])
