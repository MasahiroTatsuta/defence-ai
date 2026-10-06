"""Exercise the actual capture wrappers with tiny NumPy/torch interface stubs."""
import copy
import importlib
import struct
import sys
import tempfile
from pathlib import Path
from types import ModuleType, SimpleNamespace as NS


class Array:
    def __init__(self, values, shape):
        self.values, self.shape = list(values), tuple(shape)
        self.dtype=NS(kind='f',str='<f4');self.size=len(self.values)
    def tobytes(self):return struct.pack('<'+'f'*self.size,*self.values)
    def squeeze(self, dimension):
        assert self.shape[dimension] == 1
        return Array(self.values,self.shape[:dimension]+self.shape[dimension+1:])
    def __len__(self):return self.shape[0]
    def __iter__(self):return iter(self.values)
    def tolist(self):return self.values


class Tensor:
    def __init__(self,array):self.array=array;self.device=NS(type='cpu')
    def detach(self):return self
    def numpy(self):return self.array


def map_r(value,fn):
    if isinstance(value,dict):return {k:map_r(v,fn) for k,v in value.items()}
    if isinstance(value,(tuple,list)):return type(value)(map_r(v,fn) for v in value)
    return fn(value)


class Discrete:
    def __init__(self,n):self.n=n


SPACE=NS(spaces=(NS(spaces={k:Discrete(n) for k,n in [('turn',13),('pitch',9),('shotThreshold',6),('shotInterval',3),('target',6)]}),))
CONFIG={'actor':{k:{'apply_mask':True} for k in SPACE.spaces[0].spaces}}


class Model:
    calls=0
    action_space=SPACE;model_config=CONFIG;entity_embeds=('parent','enemy')
    def forward(self,obs,state,seq_len=None,mask=None):
        Model.calls += 1
        logits=[0.]*33+[-float('inf')]*4
        return {'policy':Tensor(Array(logits,[1,37])),
                'hidden':{'h':Tensor(Array([0.]*256,[1,256])),'c':Tensor(Array([0.]*256,[1,256]))},
                'value':Tensor(Array([0.],[1,1]))}


class Standalone:
    def __init__(self):self.model=None;self.hidden={}
    def step(self,obs,reward,done,info,name,observation_space,action_space):
        if done:return None
        if self.model is None:self.model=Model()
        def batch(x):return Tensor(Array(x.values,[1,*x.shape]))
        hidden=self.hidden.get(name,{'h':Array([0.]*256,[256]),'c':Array([0.]*256,[256])})
        output=self.model.forward(map_r(obs,batch),map_r(hidden,batch))
        self.hidden[name]=map_r(output['hidden'],lambda x:x.numpy().squeeze(0))
        return [dict(turn=0,pitch=0,shotThreshold=0,shotInterval=0,target=1)]


class CpuPolicy(Standalone):pass


def run():
    import nn_capture
    from ep1_verify import nn_rows
    numpy=ModuleType('numpy');numpy.ndarray=Array;numpy.generic=type('NumpyScalar',(),{})
    torch=ModuleType('torch');torch.Tensor=Tensor
    torch.backends=NS(cpu=NS(get_cpu_capability=lambda:'DEFAULT'))
    torch.get_num_threads=lambda:1;torch.get_num_interop_threads=lambda:1
    torch.are_deterministic_algorithms_enabled=lambda:True
    torch.__config__=NS(show=lambda:'stub configuration')
    submission=ModuleType('SubmissionAgent');submission.CpuPolicy=CpuPolicy
    model_module=ModuleType('SubmissionAgent.R8ContestTorchNNSampleForHandyRL')
    model_module.R8ContestTorchNNSampleForHandyRL=Model
    util=ModuleType('ASRCAISim1.plugins.HandyRLUtility.util');util.map_r=map_r
    replacements={'numpy':numpy,'torch':torch,'SubmissionAgent':submission,
                  'SubmissionAgent.R8ContestTorchNNSampleForHandyRL':model_module,
                  'ASRCAISim1.plugins.HandyRLUtility.util':util}
    prior={n:sys.modules.get(n) for n in replacements}
    path=nn_capture.Path;old_step=CpuPolicy.step;old_forward=Model.forward
    Model.calls=0
    try:
        sys.modules.update(replacements)
        nn_capture.Path=lambda p:NS(read_text=lambda:'model name\t: stub CPU\nflags\t: stub\n') if str(p)=='/proc/cpuinfo' else path(p)
        with tempfile.TemporaryDirectory() as temp:
            runtime=NS(views={},rng_digest=lambda:'0'*64)
            capture=nn_capture.Capture(temp,runtime);capture.install();policy=CpuPolicy()
            obs={'parent':Array([0.]*18,[1,18]),'enemy':Array([0.]*70,[5,14]),
                 'observation_mask':{'enemy':Array([1.,0.,0.,0.,0.],[5])},
                 'action_mask':(dict((k,Array([1.]*n.n,[n.n])) for k,n in SPACE.spaces[0].spaces.items()),)}
            for time in (0.,3.,6.):
                for name in ('fixture_actor0','fixture_actor1'):
                    runtime.views[name]={'time':time,'parent':name}
                    before=nn_capture.encode(obs)
                    action=policy.step(obs,0.,False,{},name,None,SPACE)
                    assert action[0]['target']==1 and nn_capture.encode(obs)==before
            capture.close(True);saved=list(nn_rows(temp))
            assert Model.calls==capture.checked==len(saved)==6 and capture.failed==0
            assert sum(r['cold_model'] for r in saved)==1
            assert all(r['forward']['arguments_before']==r['forward']['arguments_after'] for r in saved)
        return dict(forwards=6,extra_forwards=0,actions_inputs_hidden_and_RNG_unchanged=True)
    finally:
        nn_capture.Path=path;CpuPolicy.step=old_step;Model.forward=old_forward
        for n,old in prior.items():
            if old is None:sys.modules.pop(n,None)
            else:sys.modules[n]=old
