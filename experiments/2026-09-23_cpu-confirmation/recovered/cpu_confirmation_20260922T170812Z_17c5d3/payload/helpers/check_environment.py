import json
from importlib.metadata import version
from pathlib import Path
import sys

def main():
    import ASRCAISim1
    import torch
    import importlib
    agent = importlib.import_module(sys.argv[2])
    assert sys.version_info[:2] == (3, 10)
    expected = {'torch':'2.7.0', 'ray':'2.46.0', 'numpy':'1.26.4', 'pandas':'2.1.4',
                'scikit-learn':'1.6.1', 'lightgbm':'4.5.0', 'timeout-decorator':'0.5.0',
                'opencv-python-headless':'4.11.0.86'}
    versions = {name:version(name) for name in expected}
    assert all(versions[k].split('+')[0] == v for k,v in expected.items()), versions
    assert versions['torch'] == '2.7.0+cpu'
    assert not torch.cuda.is_available()
    assert agent.isUserAgentSingleAsset()
    assert agent.getUserAgentModelConfig()['maxParentNum'] == 1
    assert agent.getUserAgentClass().__name__ == 'R8ContestPyAgentSample01'
    policy = agent.getUserPolicy({})
    assert policy.model_config['use_lstm'] is True
    assert policy.model is None  # 空間が届く初回行動時にstrictロードされる。
    out = Path(sys.argv[1])
    out.write_text(json.dumps(dict(status='passed', versions=versions, cuda_visible=False,
                                  note='モデル構築とstrict重みロードはセル4の初回行動で確認'), indent=2))

if __name__ == '__main__':
    main()
