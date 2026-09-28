"""指定依存、GPU演算、更新版の周回条件をKaggleで確認する。"""
import json
from importlib.metadata import version
from pathlib import Path
import sys

import numpy as np
import torch
import ASRCAISim1
from handyrl.envs.ASRC.ASRCAISim1 import factoryConfigReplacer

def main():
    out = Path(sys.argv[1])
    assert sys.version_info[:2] == (3,10)
    expected = {'torch':'2.7.0','ray':'2.46.0','numpy':'1.26.4','pandas':'2.1.4',
                'scikit-learn':'1.6.1','lightgbm':'4.5.0',
                'timeout-decorator':'0.5.0','opencv-python-headless':'4.11.0.86'}
    actual = {p:version(p) for p in expected}
    for p, v in expected.items():
        assert actual[p].split('+')[0] == v, (p,actual[p],v)
    assert torch.cuda.is_available(), 'CUDA版torchとGPUセッションが必要です'
    x = torch.ones((32,32),device='cuda',requires_grad=True)
    (x @ x).mean().backward()
    assert x.grad is not None and torch.isfinite(x.grad).all().item()
    agents = ['r8_contest_models.R8ContestBlueEscortedAgent','r8_contest_models.R8ContestRedEscortedAgent']
    base = {'Agent':{a:{'config':{}} for a in agents}}
    seen = {a:set() for a in agents}
    rng = np.random.get_state()
    np.random.seed(713)
    try:
        for _ in range(64):
            info = {'common':{'Factory':{'PhysicalAsset':{
                'BlueEscorted1':{'config':{'dynamics':{'scale':{'vMax':1.2}}}},
                'RedEscorted1':{'config':{'dynamics':{'scale':{'vMin':0.8}}}}}}}}
            updated = factoryConfigReplacer(base,info)
            # nljsonの値は呼出しでPython値へ変換する。
            value = updated() if callable(updated) else updated
            for a, speed in zip(agents,(300.0,200.0)):
                assert abs(value['Agent'][a]['config']['velocity']-speed) < 1e-9
                seen[a].add(value['Agent'][a]['config']['isClockwise'])
        assert all(v == {'left','right'} for v in seen.values())
    finally:
        np.random.set_state(rng)
    report = dict(status='passed', versions=actual, gpu=torch.cuda.get_device_name(0),
                  cuda_backward=True, randomization_checked=True)
    (out/'environment_check.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))

if __name__ == '__main__':
    main()
