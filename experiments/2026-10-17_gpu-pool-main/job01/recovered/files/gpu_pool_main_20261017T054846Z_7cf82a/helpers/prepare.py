"""実Kaggleのpayloadを構成し、元コード/計画/報酬を照合して学習用コピーだけpatchする。"""
from pathlib import Path
import sys
from io_utils import read,save,sha

def prepare(out):
    import yaml
    from configure import pair
    from patch_runtime import patch_sources
    spec=read(out/'training_spec.json');binding=read(out/'binding.json');repo=out/'repo'
    for name,expected in binding['payload_sha256'].items():
        if sha(out/name)!=expected:raise ValueError('payload changed: '+name)
    base=yaml.safe_load((repo/'R8_contest_open_sample_S_phase2.yaml').read_text())
    reward=read(out/'reward_spec.json')
    active=read(repo/'configs/R8_contest_learning_config_S_phase2_dense.json')['Manager']['Rewards']
    models=read(repo/'configs/R8_contest_agent_ruler_reward_models.json')['Factory']['Reward']
    if active!=reward['active_order'] or {k:models[k] for k in reward['models']}!=reward['models']:raise ValueError('reward R0 changed')
    patch_sources(repo,binding['handyrl_original_sha256'])
    pair(base,spec,out/'smoke','smoke',repo/'C0')
    pair(base,spec,out/'main','main',repo/'C0')
    save(out/'prepared.json',dict(status='passed',R0_unchanged=True,warm_start_weights_only=True,
                                 optimizer_replay_fresh=True,main_requires_recovered_smoke=True))

if __name__=='__main__':prepare(Path(sys.argv[1]).resolve())
