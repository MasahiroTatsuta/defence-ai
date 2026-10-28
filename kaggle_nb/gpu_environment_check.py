"""新版wheel全bytes/ヘッダ、GPU、固定初期重みを実Kaggleで照合。"""
import importlib.metadata
import os
from pathlib import Path
import subprocess
import sys
from io_utils import read,save,sha

def main(runtime,out,dist,receipt):
    if sys.version_info[:2]!=(3,10) or sys.platform!='linux':raise RuntimeError('Linux Python3.10 required')
    from environment_manifests import load_checked_inputs
    binding, distribution, inputs = load_checked_inputs(runtime,out,receipt)
    save(out/'environment_inputs.json',inputs)
    import torch
    from ASRCAISim1.core import CoordinateType
    from distribution import verify_installed_wheels
    expected={'torch':'2.7.0','ray':'2.46.0','numpy':'1.26.4','pandas':'2.1.4','tensorflow':'2.13.0',
              'scikit-learn':'1.6.1','lightgbm':'4.5.0','timeout-decorator':'0.5.0','opencv-python-headless':'4.11.0.86'}
    versions={p:importlib.metadata.version(p) for p in expected}
    check=subprocess.run([sys.executable,'-m','pip','check'],capture_output=True,text=True)
    lines=[line for line in check.stdout.splitlines() if 'has requirement' in line]
    allowed=('tensorflow 2.13.0 has requirement numpy','tensorflow 2.13.0 has requirement typing-extensions')
    if check.returncode and (not lines or any(not line.startswith(allowed) for line in lines)):raise ValueError('unexpected dependency conflict: '+check.stdout)
    save(out/'pip_check.json',dict(returncode=check.returncode,stdout=check.stdout,stderr=check.stderr,
        allowed_existing_conflicts=['tensorflow/numpy','tensorflow/typing-extensions']))
    for p,v in expected.items():
        if versions[p].split('+')[0]!=v:raise ValueError('unexpected library: '+p+' '+versions[p])
    installed=verify_installed_wheels(dist,distribution)
    if not hasattr(CoordinateType,'FREE_VECTOR'):raise ValueError('wrong simulator wheel')
    if not torch.cuda.is_available() or torch.cuda.device_count()!=1 or 'T4' not in torch.cuda.get_device_name(0):raise ValueError('single T4 required')
    x=torch.ones(16,16,device='cuda',requires_grad=True);(x@x).sum().backward()
    if not torch.isfinite(x.grad).all():raise ValueError('CUDA backward failed')
    weight=Path(os.environ['POOL_C0_WEIGHT']).resolve()
    if not weight.is_relative_to(runtime.resolve()):raise ValueError('initial weight outside verified runtime')
    if sha(weight)!=binding['initial_weight_sha256']:raise ValueError('C0 initial checkpoint changed')
    state=torch.load(weight,map_location='cpu',weights_only=True)
    if len(state)!=315 or not all(torch.isfinite(v).all().item() for v in state.values()):raise ValueError('invalid initial state')
    save(out/'environment.json',dict(status='passed',distribution_version='1.1.0',versions=versions,
        installed_wheels=installed,FREE_VECTOR=True,cuda_backward=True,visible_gpu_count=1,gpu_name=torch.cuda.get_device_name(0),
        gpu_uuid=str(getattr(torch.cuda.get_device_properties(0),'uuid',None)),initial_weight_sha256=sha(weight),finite_tensors=len(state),
        requested_gpu_mask=os.environ['CUDA_VISIBLE_DEVICES']))

if __name__=='__main__':
    if len(sys.argv)!=5:raise ValueError('RUNTIME OUT DIST RECEIPT arguments required')
    main(*(Path(p).resolve() for p in sys.argv[1:]))
