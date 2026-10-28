import hashlib,importlib.util,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));OLD=ROOT/'experiments/2026-10-28_o1-through-zip';sys.path.insert(0,str(OLD))
spec=importlib.util.spec_from_file_location('o1_gpu_launch_guard_fixture',OLD/'launch.py');launch=importlib.util.module_from_spec(spec);spec.loader.exec_module(launch)
from kaggle_nb.gpu_reservation import ReservationError

def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def quota(used=0):return dict(quotaRefreshTime='fixture',gpuQuota=dict(timeUsed=dict(seconds=used),timeReserved={},totalTimeAllowed=dict(seconds=108000)))
class LaunchGuardTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def prepared(self):
  a=self.root/'runs/current';dest=a/'job01';dest.mkdir(parents=True)
  save(self.root/'quota_initial.json',quota());save(self.root/'source_reference.json',{})
  save(a/'notebook.ipynb',dict(cells=[]));save(a/'spec.json',dict(lease_seconds=3600,source_reference_sha256=sha(self.root/'source_reference.json')))
  save(dest/'execution.json',dict(kind='smoke',slug='fixture-current',version=1,lease_seconds=3600,kernel_inputs=[],notebook_sha256=sha(a/'notebook.ipynb'),spec_sha256=sha(a/'spec.json')))
  return a
 def test_old_stop_prepare_refuses_before_api(self):
  with patch.object(launch,'get',side_effect=AssertionError('network')),patch.object(launch,'token',side_effect=AssertionError('credential')):
   with self.assertRaises(RuntimeError):launch.prepare('smoke')
 def test_old_stop_push_refuses_before_api(self):
  with patch.object(launch,'get',side_effect=AssertionError('network')),patch.object(launch,'token',side_effect=AssertionError('credential')):
   with self.assertRaises(RuntimeError):launch.push(self.root/'absent')
 def try_push(self,attempt,q,active):
  with patch.object(launch,'HERE',self.root),patch.object(launch,'verify_current_sources'),patch.object(launch,'token',return_value='fixture-not-a-credential'),patch.object(launch,'get',return_value=q) as getter,patch.object(launch,'live_slots',return_value=([],active)),patch.object(launch,'open_api',side_effect=AssertionError('POST must not happen')) as post:
   with self.assertRaises(ReservationError):launch.push(attempt)
   post.assert_not_called();getter.assert_called_once()
  self.assertFalse((attempt/'job01/post_once.lock').exists());self.assertFalse((attempt/'job01/request.json').exists())
  return json.loads((attempt/'job01/pre_post_checks/001/gpu-reservation.json').read_text())
 def test_quota_changed_after_prepare_is_rechecked_before_post(self):
  a=self.prepared();r=self.try_push(a,quota(used=1),[]);self.assertEqual(r['total_upper_bound_seconds'],28801)
 def test_queued_local_gpu_false_blocks_actual_push(self):
  a=self.prepared();job=self.root/'runs/old/job01';job.mkdir(parents=True)
  save(job/'execution.json',dict(kind='smoke',slug='fixture-old',version=1,lease_seconds=3600))
  save(job/'request.json',dict(slug='masahirotatsuta/fixture-old',enableGpu=True,machineShape='NvidiaTeslaT4',sessionTimeoutSeconds=3600));(job/'post_once.lock').write_text('fixture')
  r=self.try_push(a,quota(),[dict(ref='masahirotatsuta/fixture-old',enableGpu=False,status='queued')]);self.assertEqual(r['total_upper_bound_seconds'],32400)
 def test_double_push_refuses_before_rewriting_request(self):
  a=self.prepared();job=a/'job01';(job/'post_once.lock').write_text('original');(job/'request.json').write_text('immutable original')
  with patch.object(launch,'HERE',self.root),patch.object(launch,'verify_current_sources') as verify,patch.object(launch,'get',side_effect=AssertionError('network')):
   with self.assertRaises(FileExistsError):launch.push(a)
   verify.assert_not_called()
  self.assertEqual((job/'request.json').read_text(),'immutable original')
 def test_gpu_flag_comes_from_known_request(self):
  with patch.object(launch,'get',side_effect=AssertionError('list false must not override local request')):
   with self.assertRaises(ReservationError):launch.check_other_active_gpu([dict(ref='u/test',enableGpu=False)],dict(bookings=[dict(ref='u/test',gpu=True)]),'fixture',self.root)
 def test_unknown_active_version_zero_is_not_cpu(self):
  with patch.object(launch,'get',return_value=dict(metadata=dict(ref='u/test',currentVersionNumber=0,enableGpu=False,machineShape='None'))):
   with self.assertRaises(ReservationError):launch.check_other_active_gpu([dict(ref='u/test',enableGpu=False)],dict(bookings=[]),'fixture',self.root)
 def test_confirmed_external_cpu_is_accepted(self):
  with patch.object(launch,'get',return_value=dict(metadata=dict(ref='u/test',currentVersionNumber=1,enableGpu=False,machineShape='None'))):launch.check_other_active_gpu([dict(ref='u/test',enableGpu=False)],dict(bookings=[]),'fixture',self.root)
 def test_old_runtime_source_input_is_rejected(self):
  # 古いInputは環境検査のパス修正を含まない。既存チェック票を更新せず拒否する。
  with self.assertRaises((AssertionError,KeyError)):launch.verify_current_sources()
if __name__=='__main__':unittest.main()
