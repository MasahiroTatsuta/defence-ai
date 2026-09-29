"""Notebookホスト側でも所有Rayログをコピー。SIGTERMでlauncher finallyを通らなくても残す。"""
import json
from pathlib import Path
import shutil

def preserve(out):
    marker=out/'ray_runtime.json'
    if not marker.exists():return
    errors=[];copied=0
    try:
        root=Path(json.loads(marker.read_text())['ray_tmp'])
        assert root.resolve().parent==Path('/tmp').resolve() and root.name.startswith('h4_gpu_ray_')
        dest=out/'ray_logs';dest.mkdir(exist_ok=True)
        for pattern in ('worker-*.out','worker-*.err','raylet.out','raylet.err'):
            for p in (root/'session_latest/logs').glob(pattern):
                try:shutil.copy2(p,dest/p.name);copied+=1
                except OSError as exc:errors.append(str(exc))
    except Exception as exc:errors.append(str(exc))
    (out/'log_preservation.json').write_text(json.dumps(dict(copied=copied,errors=errors),indent=2))

def failure_ready(out):
    p=out/'numeric_diagnostics/failure.json'
    if p.exists():
        data=json.loads(p.read_text())
        if data['status']=='failed':raise RuntimeError('数値診断で停止: '+data.get('stage','unknown')+' / '+data['reason'])
