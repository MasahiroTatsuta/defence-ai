"""stdlibの接続/改変拒否検査。native実測や実行互換性の代用にはしない。"""
import ast,copy,gzip,hashlib,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from common import HERE,ROOT,read,save,sha
sys.path.insert(0,str(HERE/'helpers'))
from codec import pack,encoded,digest,Stream,rows
import build,launch,ledger,measurement
from seed_audit import configured,python_seeds
from audit_native import check_stream

class Tests(unittest.TestCase):
 def test_configured_seed_ranges(self):
  rows=[];configured(dict(seed=27850000,max_issued=3),lambda a,b,w:rows.append((a,b)))
  self.assertIn((27850000,27850002),rows)
 def test_random_arrays_are_not_seed_declarations(self):
  rows=[];configured(dict(rng=[27850000],score=27850001.),lambda *a:rows.append(a));self.assertEqual(rows,[])
 def test_python_literal_seed_dict(self):
  rows=[];python_seeds('SEEDS=dict(resource=list(range(27850000,27850003)))',lambda a,b,w:rows.append((a,b)))
  self.assertTrue(any(a<=27850001<=b for a,b in rows))
 def test_source_bytes_and_python310(self):
  import zipfile
  source=read(HERE/'source_manifest.json');self.assertEqual(sha(HERE/'v120_native_source.zip'),source['source_sha256'])
  with zipfile.ZipFile(HERE/'v120_native_source.zip') as z:
   for name,h in source['members_sha256'].items():
    b=z.read(name);self.assertEqual(hashlib.sha256(b).hexdigest(),h)
    if name.endswith('.py'):ast.parse(b.decode(),feature_version=(3,10))
 def test_four_publication_cells(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)/'nb';build.notebook(read(HERE/'plan.json')['source_job'],root,read(HERE/'clock.json'))
   self.assertEqual(len(read(root/'notebook.ipynb')['cells']),4)
 def test_native_loader_keeps_helpers_in_tmp(self):
  with tempfile.TemporaryDirectory() as d:
   original=build.read
   def fake(p):return dict(kernel_ref='masahirotatsuta/synthetic_source') if Path(p).name=='source_completion.json' else original(p)
   with patch.object(build,'read',fake):build.notebook(read(HERE/'plan.json')['jobs'][0],Path(d)/'nb',read(HERE/'clock.json'))
   codes=launch.codes(read(Path(d)/'nb/notebook.ipynb'));self.assertEqual(len(codes),4)
   self.assertIn("HELPERS=REPO/'helpers'",build.FIRST);self.assertNotIn("HELPERS=OUT/",build.FIRST)
 def test_performance_job_rejected(self):
  with self.assertRaises(AssertionError):launch.authorize(dict(id='exploration_main_001'))
 def test_observer_preserves_action_and_rng(self):
  class Scope:
   def evidence(self):return {'restored':True}
  class Policy:model=None;hidden={};_static_mask_scope=Scope()
  p=Policy();action={'turn':1};fn=lambda p,*args:action
  with patch.object(measurement,'rng',lambda:('state',123)):
   self.assertIs(measurement.plain(p,fn,()),action);self.assertIs(measurement.measured(p,fn,()),action)
 def test_observer_rng_intervention_rejected(self):
  class Scope:
   def evidence(self):counter[0]+=1;return {'restored':True}
  class Policy:model=None;hidden={};_static_mask_scope=Scope()
  counter=[0]
  with patch.object(measurement,'rng',lambda:counter[0]):
   with self.assertRaises(AssertionError):measurement.observe(Policy(),{})
 def test_typed_codec_keeps_key_and_sequence_order(self):
  value=pack({'Blue':[1,2],'Red':(2,1)});self.assertEqual([x[0] for x in value['items']],['Blue','Red'])
  self.assertNotEqual(pack([1,2]),pack((1,2)))
 def test_stream_cap_preserves_partial(self):
  with tempfile.TemporaryDirectory() as d:
   path=Path(d)/'partial.gz';stream=Stream(path,1)
   with self.assertRaises(RuntimeError):stream.write({'a':'partial'})
   stream.close();self.assertTrue(path.exists())
 def test_retry_reserves_full_inflight_duplicate(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);a=root/'runs/001_source';(a/'job01').mkdir(parents=True)
   (a/'job01/post_once.lock').write_text('posted');save(a/'job.json',dict(id='source',all_raw_cap_bytes=16*1024**2))
   save(root/'budget_activation.json',dict(design_budget_sha256=sha(build.DESIGN/'full_pipeline_budget.json')))
   with patch.object(ledger,'HERE',root):result=ledger.snapshot(extra=dict(id='source',all_raw_cap_bytes=16*1024**2))
   self.assertEqual(result['retry_pool_bytes'],48*1024**2)
 def test_no_local_ml_imports(self):
  self.assertFalse(any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules))
 def test_target_process_save_has_no_host_psutil_dependency(self):
  for name in ('native_worker.py','replay.py'):
   tree=ast.parse((HERE/'helpers'/name).read_text())
   self.assertFalse(any(isinstance(n,ast.ImportFrom) and n.module=='runtime' for n in ast.walk(tree)))
  with tempfile.TemporaryDirectory() as d:
   from codec import save as target_save
   p=Path(d)/'report.json';target_save(p,{'status':'synthetic'});self.assertEqual(read(p),{'status':'synthetic'})
 def test_per_agent_dictionary_is_lossless_and_order_sensitive(self):
  records=[dict(kind='step',module=m,agent=m+str(i%2),input=pack({'time':i,'obs':[1,2,3]})) for i in range(20) for m in ('R','B')]
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'raw.gz';out=Stream(p,1024**2)
   for row in records:out.write(row)
   out.close();self.assertEqual(list(rows(p)),records)

if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
 save(HERE/'tests_result.json',dict(status='passed' if result.wasSuccessful() else 'failed',tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),kind='stdlib synthetic connection and mutation rejection only',native_matches=0))
 raise SystemExit(0 if result.wasSuccessful() else 1)
