"""GPU notebookのCPU検査補助が実行スクリプト隣からimportできることを検証。"""
import ast,json,subprocess,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
for role in ('Ctrain','Pmix','Pmix-route0','Pmix-route4'):
 doc=json.loads((H/f'notebook_{role}_source497_v4.ipynb').read_text());source=doc['cells'][3]['source'];tree=ast.parse(source)
 values={n.targets[0].id:ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('NATIVE_VERIFY','OFFSET_CLOCK')}
 assert set(values)=={'NATIVE_VERIFY','OFFSET_CLOCK'} and "verify_path=verify_dir/'native_verify.py';clock_path=verify_dir/'offset_clock.py'" in source
 with tempfile.TemporaryDirectory() as d:
  folder=Path(d);(folder/'native_verify.py').write_text(values['NATIVE_VERIFY']);(folder/'offset_clock.py').write_text(values['OFFSET_CLOCK'])
  script="import pathlib,sys;sys.path.insert(0,sys.argv[1]);import offset_clock,native_verify;assert pathlib.Path(offset_clock.__file__).resolve()==pathlib.Path(sys.argv[1],'offset_clock.py').resolve();assert callable(native_verify.verify)"
  subprocess.run([sys.executable,'-I','-c',script,str(folder)],check=True)
print('all four CPU verifiers import their exact adjacent offset_clock module')
