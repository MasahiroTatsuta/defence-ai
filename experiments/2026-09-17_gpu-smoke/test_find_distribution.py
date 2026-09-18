import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from find_distribution import select_distribution

class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.root = self.base/'input'
        self.root.mkdir()
        self.report = self.base/'scan.json'
        self.contents = {'asrcaisim1-2.0.1-py3-none-any.whl':b'linux simulator',
                         **{f'plugin{i}.whl':f'linux{i}'.encode() for i in range(8)}}
        self.hashes = {n:hashlib.sha256(b).hexdigest() for n,b in self.contents.items()}
    def dist(self, path, wrong=False, missing=False):
        path.mkdir(parents=True)
        (path/'requirements.txt').write_text('fixture requirements')
        for n,b in self.contents.items():
            if missing and n=='plugin7.whl':continue
            (path/n).write_bytes(b'other platform' if wrong else b)
        return path
    def select(self):
        return select_distribution(self.root,self.hashes,self.report)
    def test_single(self):
        good=self.dist(self.root/'dist/linux')
        self.assertEqual(self.select(),good)
    def test_symlink_only_and_cycle(self):
        good=self.dist(self.base/'mounted/linux')
        (self.root/'dataset').symlink_to(good.parent,target_is_directory=True)
        (good/'cycle').symlink_to(self.root,target_is_directory=True)
        self.assertEqual(self.select(),good)
    def test_aliases(self):
        good=self.dist(self.root/'datasets/owner/data/dist/linux')
        (self.root/'alias').symlink_to(good,target_is_directory=True)
        self.assertEqual(self.select(),good)
        self.assertEqual(len(json.loads(self.report.read_text())['candidates']),1)
    def test_two_identical_copies(self):
        a=self.dist(self.root/'a/linux');self.dist(self.root/'b/linux')
        self.assertEqual(self.select(),a)
        self.assertEqual(json.loads(self.report.read_text())['identical_valid_copies'],2)
    def test_wrong_platform_ignored(self):
        self.dist(self.root/'a/windows',wrong=True)
        good=self.dist(self.root/'b/linux')
        self.assertEqual(self.select(),good)
    def test_missing_input(self):
        with self.assertRaisesRegex(RuntimeError,'検出できません'):self.select()
        self.assertEqual(json.loads(self.report.read_text())['candidates'],[])
    def test_wrong_hash(self):
        self.dist(self.root/'linux',wrong=True)
        with self.assertRaisesRegex(RuntimeError,'ハッシュ一致'):self.select()
        self.assertTrue(json.loads(self.report.read_text())['candidates'][0]['mismatched'])
    def test_missing_wheel(self):
        self.dist(self.root/'linux',missing=True)
        with self.assertRaises(RuntimeError):self.select()
        self.assertIn('plugin7.whl',json.loads(self.report.read_text())['candidates'][0]['missing'])

if __name__=='__main__':unittest.main()
