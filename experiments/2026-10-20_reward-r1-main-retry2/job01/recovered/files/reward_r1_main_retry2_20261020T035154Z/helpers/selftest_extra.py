"""元CUDA故障注入と、実Torchで有効行動/-infの境界を確認。"""
from pathlib import Path
import sys
import types
from io_utils import read,save

def weight_cache_selftest(out):
    """Kaggleだけで実Torch/ModelWrapperと実Worker.load_weightを実行。Ray RPCのみ代替。"""
    import ast,os
    from collections import OrderedDict
    import torch
    from handyrl.model import ModelWrapper,to_torch
    from pool_hooks import record_weight
    tree=ast.parse(Path('handyrl/worker.py').read_text())
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Worker')
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='load_weight')
    namespace=dict(ray=types.SimpleNamespace(get=lambda value:value),to_torch=to_torch,record_weight=record_weight)
    exec(compile(ast.Module(body=[fn],type_ignores=[]),'actual patched Worker.load_weight','exec'),namespace)
    latest={k:torch.ones_like(v) for k,v in torch.nn.Linear(2,1).state_dict().items()}
    past={k:2*v for k,v in latest.items()}
    remote=lambda fn:types.SimpleNamespace(remote=fn)
    mm=types.SimpleNamespace(getTrainingWeightUpdateCount=remote(lambda p:7),getLatestTrainingWeight=remote(lambda p:[latest]),
        loadWeight=remote(lambda p,i:[past]))
    obj=types.SimpleNamespace(match_maker=mm,model_pool={'Learner':OrderedDict({0:(3,ModelWrapper(torch.nn.Linear(2,1)))})},
        get_model=lambda p:ModelWrapper(torch.nn.Linear(2,1)),numWeightsPerPolicy=50,worker_id=999,model_epoch=0)
    old=os.environ.get('POOL_ARM_DIR');os.environ['POOL_ARM_DIR']=str(out/'weight_cache_selftest')
    try:
        for weight_id in (-1,0,3,3):
            model=namespace['load_weight'](obj,'Learner',weight_id)
            target=past if weight_id>0 else latest
            if model.training or any(not torch.equal(v,target[k]) for k,v in model.model.state_dict().items()):raise AssertionError('cached model state differs')
    finally:
        if old is None:os.environ.pop('POOL_ARM_DIR')
        else:os.environ['POOL_ARM_DIR']=old
    if not isinstance(obj.model_pool['Learner'][0],tuple) or not isinstance(obj.model_pool['Learner'][3],ModelWrapper):raise AssertionError('real cache contract differs')
    return 4

def main(out):
    import torch
    from selftest_gpu import main as original
    original(out)
    from pool_models import checked_outputs
    model=types.SimpleNamespace(action_space=types.SimpleNamespace(spaces=[types.SimpleNamespace(spaces={'turn':types.SimpleNamespace(n=2),'target':types.SimpleNamespace(n=2)})]))
    obs={'action_mask':[{'turn':torch.tensor([[1.,0.]],device='cuda')}],
        'observation_mask':{'enemy':torch.tensor([[0.]],device='cuda')}}
    good=torch.tensor([[1.,-torch.inf,1.,-torch.inf]],device='cuda')
    checked_outputs(model,obs,dict(policy=good,hidden=torch.zeros(1,device='cuda')))
    rejected=0
    for bad in (torch.nan,torch.inf,-torch.inf):
        value=good.clone();value[0,0]=bad
        try:checked_outputs(model,obs,dict(policy=value))
        except ValueError:rejected+=1
        else:raise AssertionError('invalid valid-action logit accepted')
    cases=weight_cache_selftest(out)
    report=read(out/'selftest.json');report.update(valid_action_faults_rejected=rejected,masked_negative_inf_allowed=True,real_torch_weight_cache_cases=cases)
    save(out/'selftest.json',report)

if __name__=='__main__':main(Path(sys.argv[1]))
