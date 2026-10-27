import base64
import copy
import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from kaggle_nb.shared_source import build_bundle, install_bundle, proof, verify_bundle, verify_reference
from kaggle_nb.source_reference_notebook import convert_notebook, make_bundle_from_notebook


class SharedSourceTests(unittest.TestCase):
    def test_deterministic_bundle_reference_and_exact_reconstruction(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.py"
            source.write_text("value = 42\n")
            ref = build_bundle({"pkg/helper.py": source}, root / "one.zip")
            again = build_bundle({"pkg/helper.py": source}, root / "two.zip")
            self.assertEqual(ref, again)
            self.assertEqual((root / "one.zip").read_bytes(), (root / "two.zip").read_bytes())
            install_bundle(root / "one.zip", ref, root / "scratch", root / "output/reference.json")
            self.assertEqual((root / "scratch/pkg/helper.py").read_bytes(), source.read_bytes())
            self.assertEqual(verify_reference(root / "output/reference.json", root / "one.zip")["source_output_copies"], 0)
            self.assertEqual([p.name for p in (root / "output").iterdir()], ["reference.json"])
            with self.assertRaises(ValueError):
                install_bundle(root / "one.zip", ref, root / "scratch", root / "output/other.json")

    def test_changed_bundle_and_missing_member_or_source_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.py"
            source.write_text("value = 42\n")
            ref = build_bundle({"helper.py": source}, root / "bundle.zip")
            bad = copy.deepcopy(ref)
            bad["files"]["missing.py"] = proof(b"missing")
            with self.assertRaises(ValueError):
                verify_bundle(root / "bundle.zip", bad)
            (root / "bundle.zip").write_bytes((root / "bundle.zip").read_bytes() + b" ")
            with self.assertRaises(ValueError):
                install_bundle(root / "bundle.zip", ref, root / "scratch", root / "ref.json")
            self.assertFalse((root / "scratch").exists())
            self.assertFalse((root / "ref.json").exists())

    def test_traversal_link_and_extra_zip_entries_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.py"
            source.write_text("x=1\n")
            for name in ("../escape.py", "/escape.py", "pkg/../escape.py", "pkg\\escape.py"):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    build_bundle({name: source}, root / "unused.zip")
            (root / "link.py").symlink_to(source)
            with self.assertRaises(ValueError):
                build_bundle({"link.py": root / "link.py"}, root / "unused.zip")
            ref = build_bundle({"helper.py": source}, root / "bundle.zip")
            with ZipFile(root / "bundle.zip", "a") as z:
                entry = ZipInfo("../escaped.py")
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                z.writestr(entry, b"bad")
            ref["archive"] = proof((root / "bundle.zip").read_bytes())
            with self.assertRaises(ValueError):
                verify_bundle(root / "bundle.zip", ref)


class NotebookReferenceTests(unittest.TestCase):
    @staticmethod
    def notebook():
        payload = dict(SPEC={"keep": True}, JOB={"id": "fixture"}, ALLOCATION={}, GATES={},
                       HELPER_FILES={"helper.py": "v = 7\n"},
                       IMPLEMENTATION_FILES={"build/runtime/worker.py": "v = 8\n"})
        packed = base64.b64encode(gzip.compress(json.dumps(payload).encode(), mtime=0)).decode()
        first = (
            "import base64,gzip,json\n"
            f"DATA=json.loads(gzip.decompress(base64.b64decode({packed!r})))\nglobals().update(DATA)\n"
            "import hashlib,shutil,time\nfrom pathlib import Path\n"
            "STARTED=time.monotonic()\nOUT=Path(OUTPUT_ROOT)\n"
            "OUT.mkdir(); HELPERS=OUT/'helpers'; HELPERS.mkdir(); IMP=OUT/'implementation'\n"
            "for name,content in HELPER_FILES.items():\n    (HELPERS/name).write_text(content)\n"
            "for name,content in IMPLEMENTATION_FILES.items():\n    p=IMP/name\n    p.parent.mkdir(parents=True,exist_ok=True)\n    p.write_text(content)\n"
        )
        return dict(nbformat=4, nbformat_minor=5, metadata={}, cells=[
            dict(cell_type="code", metadata={}, source=s, execution_count=None, outputs=[])
            for s in [first, "assert SPEC['keep']\n", "value=(HELPERS/'helper.py').read_bytes()\n",
                      "value+= (IMP/'build/runtime/worker.py').read_bytes()\n"]])

    def test_reference_notebook_bootstrap_and_preserved_remaining_cells(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old = self.notebook()
            before = copy.deepcopy(old)
            ref = make_bundle_from_notebook(old, root / "shared.zip")
            converted = convert_notebook(old, ref, input_bundle=str(root / "shared.zip"),
                                         scratch_directory=str(root / "scratch"))
            self.assertEqual(old, before)
            self.assertEqual(old["cells"][1:], converted["cells"][1:])
            results = []
            for label, nb in (("normal", old), ("referenced", converted)):
                namespace = dict(OUTPUT_ROOT=str(root / label))
                for cell in nb["cells"]:
                    exec(compile(cell["source"], "fixture-notebook", "exec"), namespace)
                results.append(namespace["value"])
            self.assertEqual(results[0], results[1])
            self.assertFalse((root / "referenced/helpers").exists())
            self.assertFalse((root / "referenced/implementation").exists())
            verify_reference(root / "referenced/source_reference.json", root / "shared.zip")

    def test_unknown_structure_wrong_source_and_output_scratch_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old = self.notebook()
            ref = make_bundle_from_notebook(old, root / "shared.zip")
            for scratch in ("relative", "/kaggle/working", "/kaggle/working/helpers", "/tmp/../kaggle/working/x"):
                with self.subTest(scratch=scratch), self.assertRaises(ValueError):
                    convert_notebook(old, ref, input_bundle="unused.zip", scratch_directory=scratch)
            old["cells"][0]["source"] = old["cells"][0]["source"].replace("HELPERS.mkdir()", "HELPERS.mkdir(exist_ok=True); HELPERS.mkdir()")
            with self.assertRaises(ValueError):
                convert_notebook(old, ref, input_bundle="unused.zip", scratch_directory=str(root / "scratch"))


if __name__ == "__main__":
    unittest.main()
