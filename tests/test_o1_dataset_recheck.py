import ast,importlib.util,json,shutil,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
HERE=ROOT/'experiments/2026-10-28_o1-gpu-recheck-dataset';sys.path.insert(0,str(HERE))
spec=importlib.util.spec_from_file_location('dataset_recheck_saved',HERE/'saved_pair_input.py');saved=importlib.util.module_from_spec(spec);spec.loader.exec_module(saved)
spec=importlib.util.spec_from_file_location('dataset_recheck_launch',HERE/'launch.py');launch=importlib.util.module_from_spec(spec);spec.loader.exec_module(launch)
class DatasetRecheck(unittest.TestCase):
 def test_archive_roundtrip_exact(self):
  proof=json.loads((HERE/'training_reference.json').read_bytes());folder,receipt=saved.locate_and_check(ROOT/'experiments/2026-10-28_o1-gpu-recheck/transfer',proof)
  self.assertEqual(receipt['completed_training_matches'],8);self.assertEqual(receipt['additional_training_matches'],0)
  self.assertTrue(folder.parent.name.startswith('verified_training_pair_'));shutil.rmtree(folder.parent)
 def test_bad_archive_refused(self):
  proof=json.loads((HERE/'training_reference.json').read_bytes());proof['transfer_archive']['sha256']='0'*64
  with self.assertRaises(ValueError):saved.locate_and_check(ROOT/'experiments/2026-10-28_o1-gpu-recheck/transfer',proof)
 def test_transfer_bytes_counted_once_each_local_remote(self):
  from kaggle_nb.o1_retry_storage_transfer import reservation
  r=reservation([],dict(bookings=[]),'smoke',[ROOT/'experiments/2026-10-28_o1-gpu-recheck',HERE])
  ref=json.loads((HERE/'transfer_reference.json').read_bytes());self.assertEqual(r['transfer_retained_bytes'],2*ref['bytes'])
 def test_full_retention_cap_and_metadata(self):
  v=json.loads((HERE/'full_pipeline_budget.json').read_bytes());self.assertEqual(sum(v['components'].values()),v['total_reserved_bytes'])
  self.assertLess(v['total_reserved_bytes'],10*1024**3);self.assertEqual(v['components']['new_inventory_and_protocol_metadata'],128*1024**2)
  self.assertEqual(v['per_training_arm_seconds'],10800)
 def test_all_seven_roots_and_dataset_request(self):
  self.assertEqual(len(launch.LEDGER_ROOTS),7)
  text=(HERE/'launch.py').read_text();self.assertIn('[spec["dataset_input"], spec["training_dataset_input"]]',text)
  self.assertIn('metadata_report()',text)

if __name__=='__main__':unittest.main()
