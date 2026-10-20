"""接続境界のみをmock。ネットワーク/ML/native実行なし。"""
import ast
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import launch
from common import read,save,sha

class Connection(unittest.TestCase):
    def test_post_scope_lock_and_cpu_request(self):
        spec=read(launch.PREP/'campaign.json');job=spec['jobs'][0]
        with tempfile.TemporaryDirectory(dir=launch.ROOT) as tmp:
            here=Path(tmp);dest=here/'job01';dest.mkdir()
            save(dest/'execution.json',dict(slug='defence-ai-test',notebook_sha256=sha(launch.ROOT/job['notebook']),campaign_sha256=sha(launch.PREP/'campaign.json')))
            captured=[]
            class Reply:
                def __enter__(self):return self
                def __exit__(self,*args):pass
                def read(self):return b'{"versionNumber":1,"kernelId":1}'
            def send(req,timeout):captured.append(json.loads(req.data));return Reply()
            with patch.object(launch,'HERE',here),patch.object(launch,'pins',return_value=(spec,job,spec['kernel_inputs'])),patch.object(launch,'current'),patch.object(launch,'token',return_value='mock-placeholder'),patch.object(launch.subprocess,'run'),patch.object(launch.urllib.request,'urlopen',side_effect=send):
                launch.push(1)
                with self.assertRaises(FileExistsError):launch.push(1)
            self.assertEqual(len(captured),1)
            r=captured[0]
            self.assertFalse(any(r[k] for k in ('enableGpu','enableTpu','enableInternet')))
            self.assertEqual(r['kernelDataSources'],spec['kernel_inputs'])
            self.assertEqual(r['sessionTimeoutSeconds'],28800)
            nb=json.loads(r['text']);body=ast.parse(nb['cells'][0]['source']).body
            actual_job=ast.literal_eval(body[2].value)
            self.assertEqual(actual_job,job)
            self.assertEqual(len(actual_job['blocks'][0]),3)
    def test_later_jobs_rejected_before_network(self):
        with patch.object(launch,'get',side_effect=AssertionError('network forbidden')):
            with self.assertRaises(ValueError):launch.pins(2)
    def test_saved_cpu_gpu_drift_and_code_changes_rejected(self):
        spec=read(launch.PREP/'campaign.json');job=spec['jobs'][0]
        nb=read(launch.ROOT/job['notebook'])
        with tempfile.TemporaryDirectory(dir=launch.ROOT) as tmp:
            here=Path(tmp);save(here/'job01/execution.json',{'slug':'test'})
            meta=dict(currentVersionNumber=1,isPrivate=True,dockerImage=spec['docker_image'],enableGpu=True,enableTpu=False,enableInternet=False,kernelDataSources=spec['kernel_inputs'],datasetDataSources=[spec['dataset_input']])
            with patch.object(launch,'HERE',here),patch.object(launch,'pins',return_value=(spec,job,spec['kernel_inputs'])),patch.object(launch,'token',return_value='mock-placeholder'),patch.object(launch,'get',side_effect=lambda *a:dict(metadata=meta,blob={'source':json.dumps(nb)})):
                with self.assertRaisesRegex(ValueError,'CPU/offline'):launch.current(1)
                meta['enableGpu']=False;nb['cells'][2]['source']+='\nraise RuntimeError("mutated")\n'
                with self.assertRaisesRegex(ValueError,'code mismatch'):launch.current(1)

if __name__=='__main__':unittest.main()
