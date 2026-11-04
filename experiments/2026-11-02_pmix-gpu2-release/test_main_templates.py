"""本学習候補は停止guard・3h枠・4群gate・CPU importを維持。"""
import ast,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;proof=json.loads((H/'main_template_candidate.json').read_text())
for role in ('Ctrain','Pmix'):
 p=H/f'notebook_{role}_main_guarded.ipynb';raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==proof['notebook_sha256_by_role'][role]
 doc=json.loads(raw);cells=doc['cells'];assert len(cells)==4
 for cell in cells:ast.parse(cell['source'],feature_version=(3,10))
 first=cells[0]['source'];tree=ast.parse(first);spec=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SPEC' for t in n.targets))
 assert spec['mode']=='main' and "SPEC['lease_seconds']=12880" in first and "SPEC['main_input_binding']" in first and 'UNBOUND TEMPLATE' in first
 try:exec(first,{});raise AssertionError('unapproved main notebook ran')
 except RuntimeError as exc:assert 'UNBOUND TEMPLATE' in str(exc)
 assert "(112 if SPEC['mode']=='smoke' else 480)" in cells[1]['source'] and "'main',SPEC['selected']" in cells[3]['source']
 tree=ast.parse(cells[3]['source']);values={n.targets[0].id:ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('NATIVE_MAIN_VERIFY','NATIVE_MAIN_RUNNER','OFFSET_CLOCK')}
 with tempfile.TemporaryDirectory() as d:
  folder=Path(d)
  for name,key in (('native_main_verify.py','NATIVE_MAIN_VERIFY'),('native_main_single.py','NATIVE_MAIN_RUNNER'),('offset_clock.py','OFFSET_CLOCK')):(folder/name).write_text(values[key])
  subprocess.run([sys.executable,'-I','-c',"import sys;sys.path.insert(0,sys.argv[1]);import native_main_verify,native_main_single,offset_clock;assert callable(native_main_verify.verify) and callable(native_main_single.run_arm)",str(folder)],check=True)
assert proof['launch_ready'] is False
print('main guarded templates: both 3h roles require 4-route gate and import CPU verification helpers')
