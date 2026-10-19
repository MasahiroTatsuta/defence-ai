"""診断専用。正常な計算式は変えず、最初の異常を保存してTrainerの例外を親へ伝える。"""
import json
import math
import os
from pathlib import Path
import queue
import random
import threading
import time
import traceback
import numpy as np
import torch

ACTIVE=threading.local()
class NumericFailure(RuntimeError):pass

def save_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False));tmp.replace(path)

def leaves(value,path=''):
    if isinstance(value,dict):
        for k,v in value.items():yield from leaves(v,path+'/'+str(k))
    elif isinstance(value,(list,tuple)):
        for i,v in enumerate(value):yield from leaves(v,path+'/'+str(i))
    elif isinstance(value,torch.Tensor):yield path,value

def clone_tree(value,cpu=False):
    if isinstance(value,torch.Tensor):return value.detach().to('cpu').clone() if cpu else value.detach().clone()
    if isinstance(value,dict):return {k:clone_tree(v,cpu) for k,v in value.items()}
    if isinstance(value,list):return [clone_tree(v,cpu) for v in value]
    if isinstance(value,tuple):return tuple(clone_tree(v,cpu) for v in value)
    if isinstance(value,np.ndarray):return value.copy()
    return value

def scalar_failures(value,path='',allow_negative_inf=False):
    if isinstance(value,dict):
        return [r for k,v in value.items() for r in scalar_failures(v,path+'/'+str(k),allow_negative_inf)]
    if isinstance(value,(list,tuple)):
        return [r for i,v in enumerate(value) for r in scalar_failures(v,path+'/'+str(i),allow_negative_inf)]
    if isinstance(value,(float,np.floating)) and not math.isfinite(value):
        if allow_negative_inf and value==-math.inf:return []
        return [dict(path=path,shape=[],dtype=type(value).__name__,nan=int(math.isnan(value)),
                     positive_inf=int(value==math.inf),negative_inf=int(value==-math.inf))]
    return []

def inspect_tensors(value,allow_negative_inf=False):
    tensors=list(leaves(value));groups={}
    for path,t in tensors:
        ok=torch.isfinite(t)
        if allow_negative_inf:ok=ok | (t==-torch.inf)
        groups.setdefault(t.device,[]).append((path,t,ok.all()))
    bad=scalar_failures(value,allow_negative_inf=allow_negative_inf)
    for items in groups.values():
        flags=torch.stack([x[2] for x in items]).detach().cpu().tolist()
        for (path,t,_),good in zip(items,flags):
            if not good:
                bad.append(dict(path=path,shape=list(t.shape),dtype=str(t.dtype),
                                nan=int(torch.isnan(t).sum().item()),positive_inf=int((t==torch.inf).sum().item()),
                                negative_inf=int((t==-torch.inf).sum().item())))
    return bad


def current():return getattr(ACTIVE,'monitor',None)
def check_outputs(stage,outputs):
    m=current()
    if m is not None:
        m.check(stage+'/policy',outputs.get('policy'),allow_negative_inf=True)
        m.check(stage+'/other',{k:v for k,v in outputs.items() if k!='policy'})

def check_logits(params,legal_actions):
    m=current()
    if m is None:return
    m.check('distribution/input_logits',params,allow_negative_inf=True)
    masked=params
    if legal_actions is not None:
        m.check('distribution/legal_actions',legal_actions)
        masked=params-torch.where(legal_actions==1,0.,torch.inf)
    m.check('distribution/masked_logits',masked,allow_negative_inf=True)
    if not torch.isfinite(masked).any(dim=-1).all().item():
        m.stage='distribution/no_finite_choice'
        m.context={'params':params,'legal_actions':legal_actions,'masked_logits':masked}
        raise NumericFailure(m.stage)

def install_distribution_guard():
    from ASRCAISim1.plugins.HandyRLUtility.distribution import DiscreteActionDistribution
    if getattr(DiscreteActionDistribution,'_numeric_guard',False):return
    original=DiscreteActionDistribution.__init__
    def guarded(self,model,params,space=None,legal_actions=None,validate_args=None):
        check_logits(params,legal_actions)
        return original(self,model,params,space,legal_actions,validate_args)
    DiscreteActionDistribution.__init__=guarded;DiscreteActionDistribution._numeric_guard=True


class DiagnosticMonitor:
    def __init__(self,trainer):
        self.trainer=trainer;self.out=Path(os.environ['H4_DIAGNOSTIC_DIR']);self.out.mkdir(parents=True,exist_ok=True)
        self.stage='initialization';self.context={};self.snapshot={};self.hooks=[];self.last_progress=0.
        self.failure=None
    def check(self,stage,value,allow_negative_inf=False):
        self.stage=stage
        bad=inspect_tensors(value,allow_negative_inf)
        if bad:
            self.context={'bad_tensors':bad,'value':value}
            raise NumericFailure(stage+': '+str(bad[:3]))
    def begin(self,batch,hidden):
        ACTIVE.monitor=self;self.context={};self.snapshot={}
        self.stage='snapshot_before_forward';t=self.trainer
        # GPU内のコピーを1batch分だけ保持。異常時にCPUへ移して保存する。
        self.snapshot=dict(batch=dict(batch),hidden=hidden,model_before=clone_tree(t.model.state_dict()),
                           optimizer_before=clone_tree(t.optimizer.state_dict()),
                           rng=dict(python=random.getstate(),numpy=np.random.get_state(),torch=torch.get_rng_state(),
                                    cuda=torch.cuda.get_rng_state_all() if torch.cuda.is_available() else []),
                           updates_before=t.steps,model_training=t.trained_model.training,
                           train_scalars={k:v for k,v in t.args.items() if isinstance(v,(bool,int,float,str)) or v is None},
                           data_cnt_ema=getattr(t,'data_cnt_ema',None))
        self.check('batch',batch);self.check('hidden',hidden)
        self.check('parameters_before',self.snapshot['model_before']);self.check('optimizer_before',self.snapshot['optimizer_before'])
        if not self.hooks:
            install_distribution_guard()
            watched=(torch.nn.Linear,torch.nn.LSTM,torch.nn.LayerNorm,torch.nn.MultiheadAttention)
            for name,module in t.trained_model.named_modules():
                if isinstance(module,watched):
                    self.hooks.append(module.register_forward_hook(lambda mod,inputs,output,n=name:self.check('forward/module/'+n,output)))
            self.hooks.append(t.trained_model.register_forward_hook(lambda mod,inputs,output:check_outputs('forward/raw',output)))
    def gradients(self,stage):
        grads={n:p.grad for n,p in self.trainer.model.named_parameters() if p.grad is not None}
        if stage=='gradients_before_clip':self.snapshot['gradients_before_clip']=clone_tree(grads)
        self.check(stage,grads)
    def after_step(self):
        self.check('parameters_after',self.trainer.model.state_dict());self.check('optimizer_after',self.trainer.optimizer.state_dict())
        now=time.monotonic()
        if now-self.last_progress>=30:
            save_json(self.out/'progress.json',dict(status='running',pid=os.getpid(),updates_completed=self.trainer.steps+1,stage=self.stage))
            self.last_progress=now
    def capture(self,exc):
        report=dict(status='capturing',pid=os.getpid(),stage=self.stage,updates_before=getattr(self.trainer,'steps',None),
                    exception_type=type(exc).__name__,reason=str(exc),traceback=traceback.format_exc(),snapshot_saved=False)
        save_json(self.out/'failure.json',report)
        try:
            data=dict(self.snapshot,context=self.context,model_at_failure=self.trainer.model.state_dict(),
                      optimizer_at_failure=self.trainer.optimizer.state_dict(),
                      gradients={n:p.grad for n,p in self.trainer.model.named_parameters() if p.grad is not None})
            temp=self.out/'failure_bundle.tmp';torch.save(clone_tree(data,cpu=True),temp);temp.replace(self.out/'failure_bundle.pt')
            report['snapshot_saved']=True
        except BaseException as dump_error:report['snapshot_error']=repr(dump_error)
        report['status']='failed';save_json(self.out/'failure.json',report)
        return report


def run_guarded(trainer,run):
    try:run()
    except BaseException as exc:
        try:report=trainer.diagnostic.capture(exc)
        except BaseException as capture_error:report=dict(status='failed',reason=repr(exc),capture_error=repr(capture_error))
        trainer.diagnostic.failure=report
        print('DIAGNOSTIC_TRAINER_FAILURE '+json.dumps(report,ensure_ascii=False),flush=True)
    finally:ACTIVE.monitor=None

def raise_if_failed(trainer):
    failure=trainer.diagnostic.failure
    if failure is not None:raise RuntimeError('Trainer failed: '+failure.get('stage','unknown')+' '+failure['reason'])

def checked_update(trainer):
    trainer.update_flag=True
    while True:
        raise_if_failed(trainer)
        try:result=trainer.update_queue.get(timeout=1.)
        except queue.Empty:continue
        raise_if_failed(trainer);trainer.update_count+=1
        return result
