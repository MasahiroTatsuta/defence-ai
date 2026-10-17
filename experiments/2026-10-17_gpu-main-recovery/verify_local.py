"""実原票の丸め/JSON順序と、内容改変/実期限変更の拒否を確認。stdlib。"""
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];RUNTIME=ROOT/'experiments/2026-10-17_gpu-pool-main'
sys.path.insert(0,str(RUNTIME))
from io_utils import read,save,sha
sys.path.insert(0,str(HERE))
from evidence_contract import verify_storage_policy,verify_duration

class Tests(unittest.TestCase):
    def test_actual_json_same_content_and_exact_payload_bytes(self):
        spec=read(RUNTIME/'campaign.json');root,=list((RUNTIME/'job01/recovered/files').glob('gpu_pool_main_*'))
        result=verify_storage_policy(root,spec,ROOT/spec['notebook'])
        self.assertNotEqual(result['source_sha256'],result['payload_and_native_sha256'])
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp);source=root/'storage_policy.json';(folder/source.name).write_bytes(source.read_bytes())
            verify_storage_policy(folder,spec,ROOT/spec['notebook'])
            value=read(source);value['output_cap_bytes']-=1;save(folder/source.name,value)
            with self.assertRaises(ValueError):verify_storage_policy(folder,spec,ROOT/spec['notebook'])
            # 意味が同じでも、原payloadと異なるbytesへの書換えは拒否する。
            (folder/source.name).write_text(json.dumps(read(source)))
            with self.assertRaises(ValueError):verify_storage_policy(folder,spec,ROOT/spec['notebook'])
    def test_actual_rounding_and_real_duration_change_rejected(self):
        root,=list((RUNTIME/'job01/recovered/files').glob('gpu_pool_main_*'))
        clock=read(root/'smoke/A/clock.json');self.assertNotEqual(clock['deadline']-clock['t0'],1800)
        verify_duration(clock,1800)
        for shift in (1e-6,.01,1,-1):
            with self.assertRaises(ValueError):verify_duration(dict(clock,deadline=clock['deadline']+shift),1800)
        for bad in (float('nan'),float('inf')):
            with self.assertRaises(ValueError):verify_duration(dict(clock,deadline=bad),1800)

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    if not result.wasSuccessful():sys.exit(1)
    if any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules):raise RuntimeError('native imported locally')
    save(HERE/'verification.json',dict(status='passed',groups=result.testsRun,local_model_loads=0,scope='recovery-only JSON order and floating subtraction; all scientific limits preserved'))
