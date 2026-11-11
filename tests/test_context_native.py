"""Native controller/measurement wiring only. No torch, Ray, ASRC or network."""
from contextlib import ExitStack
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

SCOPE=Path(__file__).resolve().parents[1]/'experiments/2026-11-11_context-residual'
sys.path.insert(0,str(SCOPE))
import native_control as c


class NativeTests(unittest.TestCase):
    def test_measurement_observes_corrected_wrapper_output(self):
        codec=types.ModuleType('codec');codec.pack=lambda v:v;codec.digest=lambda v:v;codec.rng=lambda:None
        class Flag:
            def __init__(self,value):self.value=value
            def any(self):return self.value
        torch=types.ModuleType('torch');torch.isnan=lambda v:Flag(False);torch.isfinite=lambda v:Flag(True)
        class Base:
            def forward(self,*args,**kwargs):return {'policy':1,'hidden':None}
        class Wrapper:
            def forward(self,*args,**kwargs):return {'policy':Base().forward()['policy']+9,'hidden':None}
        original=Base.forward
        module=types.ModuleType('Toy');module.RESIDUAL_MODEL=True
        wrapper_module=types.ModuleType('Toy.residual_model');wrapper_module.SwitchResidualModel=Wrapper
        base_module=types.ModuleType('Toy.R8ContestTorchNNSampleForHandyRL');base_module.R8ContestTorchNNSampleForHandyRL=Base
        with patch.dict(sys.modules,{'codec':codec,'torch':torch,'Toy.residual_model':wrapper_module,'Toy.R8ContestTorchNNSampleForHandyRL':base_module}):
            spec=importlib.util.spec_from_file_location('measurement_context_test',SCOPE/'native_helpers/measurement_context.py')
            m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
            cache={};m.install_forward(module,cache)
            self.assertEqual(Wrapper().forward()['policy'],10)
            self.assertEqual(cache['nn']['policy'],10)
            self.assertIs(Base.forward,original)

    def test_all_blocks_wait_for_first_full_recovery_and_respect_three(self):
        with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
            root=Path(d);runs=root/'native_runs';completed=set();inflight=set();launched=[];polls={}
            stack.enter_context(patch.object(c,'HERE',root));stack.enter_context(patch.object(c,'RUNS',runs))
            stack.enter_context(patch.object(c,'verified_tls'))
            stack.enter_context(patch.dict(os.environ,{'SSL_CERT_FILE':'TEST-ONLY'}))
            for name in ('budget.json','protocol.json','clock.json','seed_binding.json'):c.save(root/name,{})
            c.save(root/'native_safety.json',{'status':'passed_before_first_POST','code_sha256':{}})
            c.save(root/'bootstrap_completion.json',{'all_attempts_recovered':True})
            def post(block,serial):
                if block>1:self.assertIn(1,completed)
                self.assertLess(len(inflight),3)
                launched.append(block);inflight.add(block)
                a=runs/f'{block:02d}_{serial:02d}'
                c.save(a/'job.json',dict(block=block,attempt_serial=serial))
                c.save(a/'job01/execution.json',dict(slug=f'defence-ai{block}'))
                return a
            def remote(url,*args):
                block=int(url.rsplit('defence-ai',1)[1]);polls[block]=polls.get(block,0)+1
                return {'status':'complete' if polls[block]>=2 else 'running'}
            def verify(a):
                block=c.read(a/'job.json')['block'];inflight.remove(block);completed.add(block)
                return dict(status='native_pair_passed',block=block)
            class Process:
                def poll(self):return None
                def terminate(self):pass
            for name,value in [('post',post),('get',remote),('verify',verify),('token',lambda:'TEST'),('fetch',lambda *a:None),('wants_retry',lambda *a:False)]:
                stack.enter_context(patch.object(c,name,side_effect=value))
            stack.enter_context(patch.object(c.subprocess,'Popen',return_value=Process()))
            stack.enter_context(patch.object(c.time,'sleep'))
            c.main()
            self.assertEqual(launched,list(range(1,7)))
            self.assertEqual(c.read(root/'native_completion.json')['matches'],12)
            self.assertFalse(inflight)


if __name__=='__main__':unittest.main()
