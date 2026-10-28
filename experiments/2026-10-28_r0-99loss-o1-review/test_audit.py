"""集計器の原票欠落/改変を正常件数へ変換しないことを検査する。"""
import gzip,hashlib,json,tempfile,unittest
from pathlib import Path
import analyze
class AuditTest(unittest.TestCase):
 def check_case(self,body,expected_body,archive_mismatch=False):
  with tempfile.TemporaryDirectory(dir=analyze.HERE) as folder:
   p=Path(folder)/'events.gz';p.write_bytes(gzip.compress(body))
   old=gzip.compress(expected_body)
   archive=dict(bytes=len(old) if archive_mismatch else p.stat().st_size,sha256=hashlib.sha256(old if archive_mismatch else p.read_bytes()).hexdigest())
   wanted=dict(bytes=len(expected_body),rows=len(expected_body.splitlines()),sha256=hashlib.sha256(expected_body).hexdigest())
   analyze.PINS.clear();return list(analyze.stream(p,wanted,archive))
 def test_valid(self):
  body=b'{"kind":"Shot"}\n{"kind":"Hit"}\n';self.assertEqual(len(self.check_case(body,body)),2)
 def test_missing_row_rejected(self):
  with self.assertRaises(AssertionError):self.check_case(b'{"kind":"Shot"}\n',b'{"kind":"Shot"}\n{"kind":"Hit"}\n')
 def test_modified_valid_json_rejected(self):
  with self.assertRaises(AssertionError):self.check_case(b'{"kind":"Hit"}\n',b'{"kind":"Shot"}\n')
 def test_compressed_original_mismatch_rejected(self):
  with self.assertRaises(AssertionError):self.check_case(b'{"kind":"Hit"}\n',b'{"kind":"Shot"}\n',True)
if __name__=='__main__':unittest.main()
