"""Finish the running read-only seed audit without waking a model."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent


def save(value):
    p = HERE/'live/seed_completion.json'
    p.parent.mkdir(exist_ok=True)
    temp = p.with_suffix('.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')
    temp.replace(p)


def main():
    deadline = datetime.fromisoformat(json.loads((HERE/'clock.json').read_bytes())['deadline_utc'])
    save(dict(status='waiting_for_initial_audit', pid=os.getpid()))
    while not (HERE/'seed_audit_summary.json').exists():
        if datetime.now(timezone.utc) >= deadline:
            raise TimeoutError('project deadline')
        time.sleep(30)
    summary = json.loads((HERE/'seed_audit_summary.json').read_bytes())
    if summary['collision']:
        raise ValueError('seed collisions require review')
    if not (HERE/'seed_binding.json').exists():
        # This closure validates exact bytes of the two symbolic API format examples.
        # It does not ignore arbitrary JSON errors or reinterpret failed matches.
        if len(summary['errors']) != 2:
            raise ValueError('unexpected initial audit error set')
        subprocess.run([sys.executable, '-B', str(HERE/'close_seed_audit.py')], check=True, cwd=HERE)
    if not (HERE/'seed_range_supplement.json').exists():
        subprocess.run([sys.executable, '-B', str(HERE/'seed_range_supplement.py')], check=True, cwd=HERE)
    binding = json.loads((HERE/'seed_binding.json').read_bytes())
    assert binding['status'] == 'audited_reserved' and binding.get('range_supplement_sha256')
    save(dict(status='all_seed_audits_passed', pid=os.getpid(), completed_utc=datetime.now(timezone.utc).isoformat(),
              new_POSTs=0, new_matches=0, new_model_calls=0))


if __name__ == '__main__':
    try:
        main()
    except BaseException as exc:
        save(dict(status='review_required', error_type=type(exc).__name__, pid=os.getpid(), new_POSTs=0))
        raise
