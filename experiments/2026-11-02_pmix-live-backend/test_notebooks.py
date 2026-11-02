import ast,json
from pathlib import Path
H=Path(__file__).resolve().parent
for role in ('Ctrain','Pmix','Pmix-route0','Pmix-route4'):
 nb=json.loads((H/('notebook_'+role+'_v2.ipynb')).read_text());assert len(nb['cells'])==4
 for c in nb['cells']:ast.parse(c['source'],feature_version=(3,10))
 first=nb['cells'][0]['source'];assert "SPEC['selected']="+repr(role) in first
 assert "SPEC['lease_seconds']="+str(3300 if role in ('Ctrain','Pmix') else 2300) in first
 assert "(112 if SPEC['mode']=='smoke' else 768)" in nb['cells'][1]['source']
 assert 'run_arms' in nb['cells'][2]['source'] and 'NATIVE_VERIFY' in nb['cells'][3]['source']
 try:exec(first,{});raise AssertionError('template unexpectedly ran')
 except RuntimeError as exc:assert 'UNBOUND TEMPLATE' in str(exc)
print('GPU2 four separate notebooks: syntax, per-job lease, route, output cap and fail-closed guard passed')
