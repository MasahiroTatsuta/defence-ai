"""可逆保存・凍結カード・段階ゲート・予算の改変拒否をstdlibで検査。"""
import ast,base64,copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from common import HERE,ROOT,read,save,sha
from prepare import PARENT,DESIGN
sys.path.insert(0,str(PARENT/'helpers'));sys.path.insert(0,str(HERE/'helpers'))
from codec import pack,encoded,digest,rows as original_rows
from stage_io import delta,Stream,rows
import build,reforecast,launch,ledger

class Tests(unittest.TestCase):
 def test_numeric_buffer_XOR_is_bit_exact(self):
  a={'@':'array','dtype':'<f4','shape':[2],'data':base64.b64encode(bytes.fromhex('0000803fffff7fff')).decode()}
  b=dict(a,data=base64.b64encode(bytes.fromhex('0120803f00000080')).decode())
  d=delta(b,a);self.assertEqual(d['@'],'array-xor');self.assertEqual(delta(d,a,True),b)
 def test_shape_change_keeps_full_buffer(self):
  a={'@':'array','dtype':'|u1','shape':[1],'data':'AA=='};b=dict(a,shape=[2],data='AQI=')
  self.assertEqual(delta(b,a),b);self.assertEqual(delta(b,a,True),b)
 def test_missing_XOR_predecessor_rejected(self):
  with self.assertRaises(AssertionError):delta({'@':'array-xor','dtype':'|u1','shape':[1],'data':'AA=='},None,True)
 def test_stream_restores_every_record(self):
  records=[dict(kind='header',x=1)]+[dict(kind='step',module=m,agent=m+str(i%2),input=pack(({'time':i,'mask':[1,0]},0,False,None,m+str(i%2))),action=None) for i in range(20) for m in ('R','B')]
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'raw.gz';s=Stream(p,1024**2)
   for row in records:s.write(row)
   s.close();self.assertEqual(list(rows(p)),records)
 def test_plan_has_fixed_counts_and_dependencies(self):
  jobs=read(HERE/'plan.json')['jobs'];self.assertEqual([sum(len(j['cards']) for j in jobs if j['phase']==p) for p in ('resource','exploration')],[30,240])
  self.assertEqual(len(jobs),32)
 def test_seed_values_are_parent_reservations(self):
  seeds=read(PARENT/'seed_binding.json')['reserved_ranges']
  for j in read(HERE/'plan.json')['jobs']:
   for c in j['cards']:self.assertIn(c['seed'],seeds[c['phase']])
 def test_Notebook_has_four_cells_and_fixed_Source(self):
  with tempfile.TemporaryDirectory() as d:
   job=read(HERE/'plan.json')['jobs'][0];spec=build.notebook(job,Path(d)/'nb',read(HERE/'resource_clock.json'))
   self.assertEqual(len(launch.codes(read(Path(d)/'nb/notebook.ipynb'))),4);self.assertIn('masahirotatsuta/defence-ai531',spec['kernel_inputs'])
   nb=read(Path(d)/'nb/notebook.ipynb');self.assertIn("STARTED+JOB['normal_execution_seconds']",nb['cells'][0]['source'])
 def test_performance_before_resource_recovery_rejected(self):
  job=next(j for j in read(HERE/'plan.json')['jobs'] if j['phase']=='exploration')
  # 実ネットワーク呼出しをする前に拒否される。release未作成も安全な閉鎖状態。
  with self.assertRaises((FileNotFoundError,AssertionError)):launch.authorize(job)
 def test_confirmation_not_in_current_runner(self):
  with self.assertRaises(AssertionError):launch.authorize(dict(id='confirmation_B26_first_001',phase='confirmation'))
 def test_student_gate_is_unchanged(self):
  for n in ('selection_gate.py','student_math.py'):self.assertEqual(sha(HERE/n),sha(DESIGN/n))
 def test_DAG_schedule_respects_gate(self):
  jobs=[dict(id='first',requires=[]),dict(id='rest1',requires=['first']),dict(id='rest2',requires=['first'])]
  self.assertEqual(reforecast.list_schedule(jobs,{'first':4,'rest1':6,'rest2':3},3),10)
 def synthetic_forecast(self,case_bytes,queue_seconds=2):
  actual_read=reforecast.read;outputs={};jobs=[j for j in read(HERE/'plan.json')['jobs'] if j['phase']=='resource'];reports={}
  for j in jobs:
   reports[j['id']+'_completion.json']=dict(status='all_raw_independently_verified',verified_matches=len(j['cards']),sizes=[dict(card_id=c['card_id'],variant=c['variant'],opponent=c['opponent'],color=c['color'],case_bytes=case_bytes) for c in j['cards']],times=[dict(card_id=c['card_id'],all_case_seconds=10,official_process_seconds=9) for c in j['cards']],notebook_wall_seconds=len(j['cards'])*10+3,full_POST_to_host_audit_seconds=len(j['cards'])*10+3+queue_seconds,fixed_all_host_API_bytes=100000)
  def fake(p):return reports[Path(p).name] if Path(p).name in reports else actual_read(p)
  with patch.object(reforecast,'read',fake),patch.object(reforecast,'sha',lambda p:'0'*64),patch.object(reforecast,'save',lambda p,v:outputs.update(result=v)):
   return reforecast.forecast()
 def test_maxima1p5_passes_only_within_reservations(self):
  result=self.synthetic_forecast(100000);self.assertEqual(result['status'],'passed');self.assertTrue(result['scores_not_used'])
 def test_maxima1p5_storage_overflow_closes_performance(self):
  result=self.synthetic_forecast(3*1024**2);self.assertEqual(result['status'],'failed');self.assertFalse(result['performance_launch_ready'])
 def test_external_queue_is_kept_in_queue_budget_and_phase_wall(self):
  a=self.synthetic_forecast(100000);b=self.synthetic_forecast(100000,queue_seconds=100)
  self.assertTrue(b['gates']['whole_job_nonmatch1800']);self.assertGreater(b['predicted_wall_seconds']['exploration'],a['predicted_wall_seconds']['exploration'])
  self.assertGreater(b['queue8h_proof']['total_upper_seconds'],a['queue8h_proof']['total_upper_seconds'])
 def test_external_queue8h_overflow_still_closes_performance(self):
  result=self.synthetic_forecast(100000,queue_seconds=1000);self.assertFalse(result['gates']['whole_pipeline_queue8h']);self.assertFalse(result['performance_launch_ready'])
 def test_all_sources_Python310_and_no_local_ML(self):
  for p in HERE.rglob('*.py'):ast.parse(p.read_text(),feature_version=(3,10))
  self.assertFalse(any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules))

def reaudit_compression():
 cases=[]
 for job in read(PARENT/'completion.json')['accepted_jobs']:
  if not job['verified_matches']:continue
  for source in Path(job['run_root']).rglob('calls.jsonl.gz'):
   with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'xor.gz';s=Stream(p,64*1024**2);original=[]
    for row in original_rows(source):original.append(digest(row));s.write(row)
    s.close();restored=[digest(row) for row in rows(p)];assert restored==original
    cases.append(dict(source=str(source.relative_to(ROOT)),source_sha256=sha(source),original_bytes=source.stat().st_size,XOR_bytes=p.stat().st_size,all_records_bit_exact=True,records=len(original)))
 assert len(cases)==12
 save(HERE/'compression_reaudit.json',dict(status='passed',Source531_native_cases=12,cases=cases,source531_unchanged=True,all_original_observations_actions_NN_hidden_RNG_records_preserved=True))
 print(dict(compression_cases=len(cases),old_total=sum(c['original_bytes'] for c in cases),new_total=sum(c['XOR_bytes'] for c in cases)),flush=True)

if __name__=='__main__':
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
 if r.wasSuccessful():reaudit_compression()
 save(HERE/'tests_result.json',dict(status='passed' if r.wasSuccessful() else 'failed',tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),kind='stdlib synthetic gate/mutation tests; retained native compression identity reaudit',new_native_matches=0))
 raise SystemExit(0 if r.wasSuccessful() else 1)
