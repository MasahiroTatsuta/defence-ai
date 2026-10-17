"""回収器だけの補正。原本/科学的な期限/学習ソースを変更しない。stdlib。"""
import ast
import base64
import hashlib
import io
import json
import math
from pathlib import Path
import zipfile
from io_utils import read,sha

RUNTIME=Path(__file__).resolve().parent.parent/'2026-10-17_gpu-pool-main'

def verify_storage_policy(root,spec,notebook):
    source=RUNTIME/'storage_policy.json'
    if sha(source)!=spec['storage_policy_sha256']:raise ValueError('frozen storage source changed')
    tree=ast.parse(read(notebook)['cells'][0]['source'])
    encoded=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='ARCHIVE' for t in n.targets))
    raw=base64.b64decode(encoded)
    if hashlib.sha256(raw).hexdigest()!=spec['archive_sha256']:raise ValueError('submitted payload changed')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:payload=archive.read('storage_policy.json')
    native=(root/'storage_policy.json').read_bytes()
    if native!=payload or json.loads(payload)!=read(source):raise ValueError('storage policy content/payload bytes changed')
    return dict(status='passed',source_sha256=sha(source),payload_and_native_sha256=hashlib.sha256(payload).hexdigest(),json_equal=True)

def verify_duration(clock,expected):
    start=clock['t0'];deadline=clock['deadline']
    if not all(math.isfinite(x) for x in (start,deadline)):raise ValueError('nonfinite barrier')
    error=abs((deadline-start)-expected)
    tolerance=2*(math.ulp(deadline)+math.ulp(start))
    if error>tolerance:raise ValueError('barrier duration changed')
    return dict(duration=deadline-start,expected=expected,rounding_error=error,max_rounding_error=tolerance)
