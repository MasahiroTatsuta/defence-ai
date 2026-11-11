"""Lossless packed rows and hard storage cap; no ML/native/API imports."""
import hashlib,importlib.util,json,sys,tempfile,unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SCOPE=ROOT/'experiments/2026-11-11_context-compact'
sys.path.insert(0,str(ROOT/'experiments/2026-11-06_v120-native-source/helpers'))
spec=importlib.util.spec_from_file_location('compact_stage_io_test',SCOPE/'native_helpers/stage_io.py')
io=importlib.util.module_from_spec(spec);spec.loader.exec_module(io)

class CompactTests(unittest.TestCase):
 def test_all_rows_types_order_and_digest_unchanged(self):
  values=[{'kind':'header','spaces':'unchanged'},
          {'kind':'step','input':{'@':'array','dtype':'<f8','shape':[1,2],'data':'AAAAAAAA8D8AAAAAAAAAQA=='},'action':{'turn':-0.0,'pitch':1.1234567890123457},'rng_before':'a'*64},
          {'kind':'external_rng','state':{'@':'tuple','items':[True,None,132,-7,3.0]}}]
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'calls.jsonl.xz';stream=io.Stream(p,1024**2)
   for row in values:stream.write(row)
   receipt=stream.close();actual=list(io.rows(p))
   self.assertEqual(actual,values);self.assertEqual(receipt['rows'],3)
   canonical=b''.join(io.encoded(r)+b'\n' for r in values)
   self.assertEqual(b''.join(io.encoded(r)+b'\n' for r in actual),canonical)
   self.assertEqual(receipt['uncompressed_sha256'],hashlib.sha256(canonical).hexdigest())
   self.assertEqual(receipt['compressed_bytes'],p.stat().st_size)
 def test_cap_failure_preserves_bounded_partial(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'partial.xz';stream=io.Stream(p,1)
   with self.assertRaises(RuntimeError):stream.write({'kind':'header','fixture':'nonempty'})
   stream.close();self.assertTrue(p.exists());self.assertLessEqual(p.stat().st_size,1)

if __name__=='__main__':unittest.main()
