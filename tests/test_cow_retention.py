import ctypes
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from kaggle_nb.cow_retention import attributes, clone_identical, sha, _native, _set_birthtime


@unittest.skipUnless(sys.platform == "darwin", "macOS clonefileの実filesystem検査")
class CloneTests(unittest.TestCase):
    def test_real_clone_preserves_target_attributes_and_is_copy_on_write(self):
        import os
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            a, b = root/"a", root/"b"
            a.write_bytes(b"source data"*1024)
            b.write_bytes(a.read_bytes())
            _set_birthtime(a, (1500000000, 123456789))
            _set_birthtime(b, (1600000000, 987654321))
            b.chmod(0o600)
            os.utime(b, ns=(1600000000000000000, 1600000000000000123))
            value = ctypes.create_string_buffer(b"target xattr")
            self.assertEqual(_native().setxattr(os.fsencode(b), b"com.defenceai.fixture", value, 12, 0, 0), 0)
            before = attributes(b)
            result = clone_identical(a, b, sha(a), prepared_directory=root/"prepared")
            self.assertTrue(result["independent_inode"])
            self.assertEqual(attributes(b), before)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            b.write_bytes(b"private change")
            self.assertEqual(a.read_bytes(), b"source data"*1024)

    def test_bad_hash_or_failed_clone_never_changes_original(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            a, b = root/"a", root/"b"
            a.write_bytes(b"same")
            b.write_bytes(b"same")
            with self.assertRaises(ValueError):
                clone_identical(a, b, "0"*64)
            class FailedNative:
                def clonefile(self, *args):
                    ctypes.set_errno(95)
                    return -1
            with self.assertRaises(OSError):
                clone_identical(a, b, sha(a), native=FailedNative())
            self.assertEqual(b.read_bytes(), b"same")
            self.assertFalse(b.with_name("b.cow-prepared").exists())


if __name__ == "__main__":
    unittest.main()
