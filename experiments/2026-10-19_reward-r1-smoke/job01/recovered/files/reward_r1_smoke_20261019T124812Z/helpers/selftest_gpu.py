"""Kaggle専用。小さい実CUDAモデルで故障注入し、長時間学習前に診断器を検査。Ray起動なし。"""
import copy
import json
import os
from pathlib import Path
import queue
import sys
import time
import types
import torch
import gymnasium as gym
from ASRCAISim1.plugins.HandyRLUtility.distribution import DiscreteActionDistribution
import handyrl.train as training
from numeric_diagnostics import DiagnosticMonitor,run_guarded,checked_update,check_logits,ACTIVE,save_json

class Tiny(torch.nn.Module):
    def __init__(self):
        super().__init__();self.linear=torch.nn.Linear(3,3);self.mode='healthy'
    def forward(self,x,hidden=None):
        p=self.linear(x)
        if self.mode=='forward':p=p*float('nan')
        return {'policy':p}
    def init_hidden(self,*args):return None

class BadGradient(torch.autograd.Function):
    @staticmethod
    def forward(ctx,x):return x.clone()
    @staticmethod
    def backward(ctx,grad):return torch.full_like(grad,float('nan'))

class HugeGradient(torch.autograd.Function):
    @staticmethod
    def forward(ctx,x):return x.clone()
    @staticmethod
    def backward(ctx,grad):return torch.full_like(grad,1.e30)


def main(out):
    assert torch.cuda.is_available();out.mkdir(parents=True,exist_ok=True)
    torch.manual_seed(73);seed_model=Tiny().cuda();initial=copy.deepcopy(seed_model.state_dict())
    x=torch.tensor([[1.,2.,3.],[2.,0.,1.]],device='cuda')
    original_loss=training.compute_loss;original_get=training.ray.get;cases=[]
    try:
        for mode,expected in [('healthy',None),('batch','batch'),('forward','forward/raw/policy'),
                              ('legal','distribution/no_finite_choice'),('loss','loss'),
                              ('gradient','gradients_before_clip'),('norm','gradient_norm'),
                              ('step','parameters_after'),('optimizer','optimizer_after'),('exception','batch_wait')]:
            folder=out/mode;os.environ['H4_DIAGNOSTIC_DIR']=str(folder)
            model=Tiny().cuda();model.load_state_dict(initial);model.mode=mode
            t=training.Trainer.__new__(training.Trainer)
            t.model=t.wrapped_model=t.trained_model=model;t.model_for_eval=copy.deepcopy(model)
            t.optimizer=torch.optim.Adam(model.parameters(),lr=.001,weight_decay=1e-5)
            t.params=list(model.parameters());t.gpu=1;t.steps=0;t.update_count=0;t.update_flag=True
            t.update_queue=queue.Queue(maxsize=1);t.reset_weight_queue=queue.Queue();t.auto_tune_lr=False;t.use_auxiliary_tasks=False
            t.args={};t.summary_writer=types.SimpleNamespace(add_scalar=lambda *a:None,flush=lambda:None)
            t.replay_buffer=types.SimpleNamespace(get_metrics=types.SimpleNamespace(remote=lambda:{}))
            t.diagnostic=DiagnosticMonitor(t)
            inputs=x.clone()
            if mode=='batch':inputs[0,0]=float('nan')
            def batch():
                if mode=='exception':raise ValueError('injected batch failure')
                return {'x':inputs,'value':torch.zeros(2,1,1,device='cuda'),'ep_indices':[(1,0)]}
            t.batcher=types.SimpleNamespace(batch=batch)
            def loss(batch,model,hidden,args,replay):
                outputs=model(batch['x'],hidden)
                legal=torch.zeros_like(outputs['policy']) if mode=='legal' else torch.ones_like(outputs['policy'])
                DiscreteActionDistribution(types.SimpleNamespace(model=model),outputs['policy'],gym.spaces.Discrete(3),legal)
                prediction=outputs['policy']
                if mode=='gradient':prediction=BadGradient.apply(prediction)
                if mode=='norm':prediction=HugeGradient.apply(prediction)
                value=prediction.square().sum()
                if mode=='loss':value=value*float('nan')
                return {'total':value},1.
            training.compute_loss=loss;training.ray.get=lambda v:v
            if mode in ('step','optimizer'):
                original_step=t.optimizer.step
                def step():
                    original_step()
                    with torch.no_grad():
                        if mode=='step':next(model.parameters()).fill_(float('nan'))
                        else:t.optimizer.param_groups[0]['lr']=float('nan')
                t.optimizer.step=step
            run_guarded(t,t.train)
            if expected is None:
                assert t.diagnostic.failure is None and t.steps==1
                # 同じ式を診断なしで1更新し、重み・optimizerの一致を確認。
                reference=Tiny().cuda();reference.load_state_dict(initial)
                opt=torch.optim.Adam(reference.parameters(),lr=.001,weight_decay=1e-5)
                opt.zero_grad();reference(x)['policy'].square().sum().backward()
                torch.nn.utils.clip_grad_norm_(list(reference.parameters()),4.0);opt.step()
                assert all(torch.equal(model.state_dict()[k].cpu(),v.cpu()) for k,v in reference.state_dict().items())
                for i,values in opt.state_dict()['state'].items():
                    assert all(torch.equal(v.cpu(),t.optimizer.state_dict()['state'][i][k].cpu()) for k,v in values.items())
                t.update_queue.put(('healthy',1));assert checked_update(t)==('healthy',1)
                # 正常な部分的-infマスクを誤検知しない。
                ACTIVE.monitor=t.diagnostic;check_logits(torch.tensor([[0.,-torch.inf,1.]],device='cuda'),None);ACTIVE.monitor=None
            else:
                report=json.loads((folder/'failure.json').read_text());assert report['stage']==expected and report['snapshot_saved']
                assert (folder/'failure_bundle.pt').stat().st_size>0
                start=time.monotonic()
                try:checked_update(t)
                except RuntimeError:pass
                else:raise AssertionError('thread exception not propagated')
                assert time.monotonic()-start<2
                learner=training.Learner.__new__(training.Learner);learner.trainer=t
                try:learner.isRunning()
                except RuntimeError:pass
                else:raise AssertionError('main polling ignored failure')
            cases.append(dict(mode=mode,expected_stage=expected,status='passed'))
    finally:
        ACTIVE.monitor=None;training.compute_loss=original_loss;training.ray.get=original_get
    save_json(out/'selftest.json',dict(status='passed',device='cuda',cases=cases,healthy_update_equal=True))
    print('CUDA numeric diagnostics selftest passed',flush=True)

if __name__=='__main__':main(Path(sys.argv[1]))
