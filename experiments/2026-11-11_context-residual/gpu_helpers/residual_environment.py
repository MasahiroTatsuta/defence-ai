"""Linux/T4 runtime check against v1.2.0 wheel bytes and initial339 state."""
import importlib.metadata,json,os,sys
from pathlib import Path

def main(runtime,out,dist):
    assert sys.platform=='linux' and sys.version_info[:2]==(3,10)
    import torch
    from distribution import verify_installed_wheels
    from io_utils import read,save,sha
    runtime,out,dist=map(Path,(runtime,out,dist))
    expected={'torch':'2.7.0','ray':'2.46.0','numpy':'1.26.4','pandas':'2.1.4','tensorflow':'2.13.0','scikit-learn':'1.6.1','lightgbm':'4.5.0','timeout-decorator':'0.5.0','opencv-python-headless':'4.11.0.86'}
    versions={k:importlib.metadata.version(k) for k in expected}
    assert all(versions[k].split('+')[0]==v for k,v in expected.items())
    installed=verify_installed_wheels(dist,read(runtime/'distribution_v120.json'))
    assert torch.cuda.is_available() and torch.cuda.device_count()==1 and 'T4' in torch.cuda.get_device_name(0)
    x=torch.ones(16,16,device='cuda',requires_grad=True);(x@x).sum().backward();assert bool(torch.isfinite(x.grad).all())
    contract=read(runtime/'model_contract.json');weight=runtime/'initial/model.pth'
    assert sha(weight)==contract['initial_checkpoint_sha256']
    state=torch.load(weight,map_location='cpu',weights_only=True)
    assert len(state)==339 and sum(k.startswith('base.') for k in state)==315
    assert all(bool(torch.isfinite(v).all()) for v in state.values())
    save(out/'environment.json',dict(status='passed',distribution_version='1.2.0',versions=versions,installed_wheels=installed,
       initial_sha256=sha(weight),state_tensors=339,cuda_backward=True,gpu_name=torch.cuda.get_device_name(0),
       gpu_uuid=str(getattr(torch.cuda.get_device_properties(0),'uuid',None))))

if __name__=='__main__':main(*sys.argv[1:])
