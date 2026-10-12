"""新版基準評価の固定計画と共通I/O。標準ライブラリのみ。"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OWNER = 'masahirotatsuta'
FROZEN = ROOT / 'experiments/2026-10-12_simulator-v110-cpu-smoke/recovered/files/v110_cpu_smoke_20261011T174313Z_c28c9d/v110_runtime_bundle'
MIGRATION = ROOT / 'experiments/2026-10-12_simulator-v1.1.0-migration'
VENV = '/tmp/defence_submission_venv310/bin/python'
API_RECORDS = ('metadata.json', 'status.json', 'output-index.json', 'notebook.ipynb', 'kernel-log.json', 'kernel-log.txt')


def read(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.saving')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    temporary.replace(path)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def stamp():
    return datetime.now(timezone.utc).isoformat()


def plan():
    return read(HERE / 'campaign.json')


def directory(job):
    return HERE / job['name']


def code_hashes(notebook):
    return [hashlib.sha256((''.join(c['source']) if isinstance(c['source'], list) else c['source']).encode()).hexdigest()
            for c in notebook['cells'] if c['cell_type'] == 'code']


def ready_jobs(campaign, completed, active, attempted, stopped):
    if stopped:
        return []
    slots = campaign['max_parallel'] - len(active)
    return [job for job in campaign['jobs'] if not job.get('reused_from') and job['job'] not in attempted
            and set(job['requires']) <= completed][:max(0, slots)]
