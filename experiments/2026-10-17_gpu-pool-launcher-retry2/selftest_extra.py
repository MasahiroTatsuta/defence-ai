"""元CUDA故障注入と、実Torchで有効行動/-infの境界を確認。"""
from pathlib import Path
import sys
import types
from io_utils import read,save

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
    report=read(out/'selftest.json');report.update(valid_action_faults_rejected=rejected,masked_negative_inf_allowed=True)
    save(out/'selftest.json',report)

if __name__=='__main__':main(Path(sys.argv[1]))
