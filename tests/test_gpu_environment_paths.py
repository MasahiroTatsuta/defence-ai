import ast,copy,hashlib,importlib.metadata,json,os,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from kaggle_nb.environment_manifests import load_checked_inputs
VERSIONS={'torch':'2.7.0','ray':'2.46.0','numpy':'1.26.4','pandas':'2.1.4','tensorflow':'2.13.0','scikit-learn':'1.6.1','lightgbm':'4.5.0','timeout-decorator':'0.5.0','opencv-python-headless':'4.11.0.86'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x))
def read(p):return json.loads(Path(p).read_bytes())
def module(name,**attrs):m=types.ModuleType(name);m.__dict__.update(attrs);return m
class Flag:
 def item(self):return True
 def __bool__(self):return True
class Tensor:
 def __init__(self,calls):self.calls=calls;self.grad=self
 def __matmul__(self,other):return self
 def sum(self):return self
 def backward(self):self.calls.append('stub_backward')
class EnvironmentPathsTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name).resolve();self.runtime=self.base/'runtime';self.out=self.base/'out';self.dist=self.base/'dist'
  for p in [self.runtime,self.out,self.dist]:p.mkdir()
  (self.runtime/'initial').mkdir();self.weight=self.runtime/'initial/model.pth';self.weight.write_bytes(b'stdlib-fixture-not-a-model')
  save(self.runtime/'binding.json',dict(initial_weight_sha256=sha(self.weight)))
  save(self.runtime/'distribution.json',dict(distribution_version='1.1.0',fixture=True))
  self.receipt=self.out/'source_receipt.json';self.receipt_data=dict(schema='shared-source-input-v1',status='all_members_verified',source_output_copies=0,installed_directory=str(self.runtime),reference=dict(files={n:dict(bytes=(self.runtime/n).stat().st_size,sha256=sha(self.runtime/n)) for n in ['binding.json','distribution.json']}));save(self.receipt,self.receipt_data)
 def tearDown(self):self.tmp.cleanup()
 def load(self):return load_checked_inputs(self.runtime,self.out,self.receipt)
 def test_empty_output_manifests_not_required(self):
  binding,distribution,receipt=self.load();self.assertEqual(binding['initial_weight_sha256'],sha(self.weight));self.assertEqual(distribution['distribution_version'],'1.1.0');self.assertEqual(receipt['source_manifest_output_copies'],0)
  self.assertEqual([p.name for p in self.out.iterdir()],['source_receipt.json'])
 def test_missing_runtime_manifest_is_not_replaced_from_output(self):
  (self.out/'distribution.json').write_bytes((self.runtime/'distribution.json').read_bytes());(self.runtime/'distribution.json').unlink()
  with self.assertRaises(ValueError):self.load()
 def test_modified_runtime_manifest_rejected(self):
  save(self.runtime/'binding.json',dict(initial_weight_sha256='0'*64))
  with self.assertRaises(ValueError):self.load()
 def test_unverified_receipt_rejected(self):
  for field,value in [('status','pending'),('installed_directory',str(self.out)),('source_output_copies',1)]:
   with self.subTest(field=field):
    data=copy.deepcopy(self.receipt_data);data[field]=value;save(self.receipt,data)
    with self.assertRaises(ValueError):self.load()
 def test_runtime_and_output_must_be_disjoint(self):
  with self.assertRaises(ValueError):load_checked_inputs(self.runtime,self.runtime,self.receipt)
  nested=self.runtime/'output';nested.mkdir()
  with self.assertRaises(ValueError):load_checked_inputs(self.runtime,nested,self.receipt)
 def test_manifest_symlink_rejected(self):
  original=self.runtime/'distribution.json';copy_path=self.base/'moved.json';original.rename(copy_path);original.symlink_to(copy_path)
  with self.assertRaises(ValueError):self.load()
 def native_stubs(self):
  calls=[];x=Tensor(calls)
  def load(path,**kwargs):self.assertEqual(Path(path),self.weight);self.assertTrue(kwargs['weights_only']);calls.append('stub_load315');return {str(i):x for i in range(315)}
  def verify(dist,distribution):self.assertEqual(Path(dist),self.dist);self.assertEqual(distribution,read(self.runtime/'distribution.json'));calls.append('stub_wheels');return dict(fixture='stub_verified')
  torch=module('torch',ones=lambda *a,**kw:x,isfinite=lambda v:types.SimpleNamespace(all=lambda:Flag()),load=load,cuda=types.SimpleNamespace(is_available=lambda:True,device_count=lambda:1,get_device_name=lambda n:'Tesla T4',get_device_properties=lambda n:types.SimpleNamespace(uuid='FIXTURE-UUID')))
  mods={'torch':torch,'ASRCAISim1':module('ASRCAISim1'),'ASRCAISim1.core':module('ASRCAISim1.core',CoordinateType=types.SimpleNamespace(FREE_VECTOR=1)),'distribution':module('distribution',verify_installed_wheels=verify),'io_utils':module('io_utils',read=read,save=save,sha=sha),'environment_manifests':sys.modules[load_checked_inputs.__module__]}
  return calls,mods
 def execute(self,source,call):
  calls,mods=self.native_stubs();namespace={'__name__':'fixture_module'}
  with patch.dict(sys.modules,mods),patch.object(sys,'platform','linux'),patch.object(sys,'version_info',(3,10,13)),patch.dict(os.environ,POOL_C0_WEIGHT=str(self.weight),CUDA_VISIBLE_DEVICES='FIXTURE-UUID'),patch('importlib.metadata.version',side_effect=VERSIONS.__getitem__),patch('subprocess.run',return_value=types.SimpleNamespace(returncode=0,stdout='',stderr='')):
   exec(compile(source,'environment-check-fixture','exec'),namespace);call(namespace)
  return calls
 def test_previous_output_path_failure_reproduced(self):
  path=ROOT/'experiments/2026-10-20_reward-r1-main-retry2/job01/recovered/files/reward_r1_main_retry2_20261020T035154Z/helpers/environment_check.py'
  with self.assertRaises(FileNotFoundError):self.execute(path.read_text(),lambda ns:ns['main'](self.out,self.dist))
 def test_repaired_main_writes_only_reports_to_output(self):
  calls=self.execute((ROOT/'kaggle_nb/gpu_environment_check.py').read_text(),lambda ns:ns['main'](self.runtime,self.out,self.dist,self.receipt))
  self.assertEqual(calls,['stub_wheels','stub_backward','stub_load315']);self.assertEqual(read(self.out/'environment.json')['status'],'passed')
  self.assertFalse((self.out/'binding.json').exists());self.assertFalse((self.out/'distribution.json').exists())
  self.assertEqual(read(self.out/'environment_inputs.json')['manifests'],self.receipt_data['reference']['files'])
 def test_real_second_notebook_cell_passes_runtime_out_dist_receipt(self):
  path=ROOT/'experiments/2026-10-28_o1-through-zip/build.py';tree=ast.parse(path.read_text());cell=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SECOND' for t in n.targets));command_args=[]
  def execute_cell(ns):
   def run(args,*a,**kw):
    command_args.append(args)
    if 'environment_check.py' in str(args):
     self.assertEqual(args[-4:],[str(self.runtime),str(self.out),str(self.dist),str(self.receipt)])
     ns['main'](*(Path(p) for p in args[-4:]))
   context=dict(Path=Path,os=os,RUNTIME=self.runtime,OUT=self.out,DIST=self.dist,HELPERS=self.runtime/'helpers',REPO=self.runtime/'repo',GPU_UUID='FIXTURE-UUID',SPEC=dict(run_name='fixture',mode='smoke'),DEADLINE=10**12,run=run,snapshot=lambda s:None)
   exec(compile(cell,'actual-notebook-second-cell','exec'),context)
  self.execute((ROOT/'kaggle_nb/gpu_environment_check.py').read_text(),execute_cell)
  self.assertEqual(len(command_args),2)
 def test_repaired_cli_requires_explicit_four_paths(self):
  source=(ROOT/'kaggle_nb/gpu_environment_check.py').read_text()
  def entry(ns):
   ns['__name__']='__main__'
   with patch.object(sys,'argv',['environment_check.py',str(self.runtime),str(self.out),str(self.dist),str(self.receipt)]):exec(compile(source,'actual-cli','exec'),ns)
  self.execute(source,entry);self.assertTrue((self.out/'environment.json').exists())
if __name__=='__main__':unittest.main()
