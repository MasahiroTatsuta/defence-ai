"""固定重みから始める疎通設定。報酬/学習モデル/観測/更新条件は維持。"""
import copy
import hashlib
import json
from pathlib import Path
import sys
import yaml
from smoke_config import make_config

WEIGHT_SHA='0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d'


def prepare(out,sample):
    import H4
    initial=out/'Learner-50.pth'
    assert hashlib.sha256(initial.read_bytes()).hexdigest()==WEIGHT_SHA
    base=yaml.safe_load((sample/'R8_contest_open_sample_S_phase2.yaml').read_text())
    config=make_config(base,out/'training')
    config['policy_config']['Learner']['initial_weight']=str(initial)
    config['policy_config']['H4']=dict(multi_port=False,active_limit=None,is_internal=False,populate=None,
        rating_initial=1500,rating_fixed=True,initial_weight=None,model_class='FrozenH4Model',model_config={})
    config['match_maker_args']['match_maker_class']='H4SmokeMatchMaker'
    assert config['match_maker_args']['match_config']['warm_up_episodes']==0
    assert config['train_args']['Learner']['replay_buffer_config']['discard_untrainable_players']
    extra=dict(Factory=dict(Agent=dict(FrozenH4=dict(**{'class':'FrozenH4Agent'},config=H4.getUserAgentModelConfig()))),
        Manager=dict(AgentConfigDispatcher=dict(
            H4_e=dict(type='External',model='FrozenH4',policy='H4'),
            H4=dict(type='broadcast',number=4,element=dict(type='alias',alias='H4_e')))))
    config['env_args']['env_config']['config'].append(extra)
    (out/'training_config.yaml').write_text(yaml.safe_dump(config,sort_keys=False))
    (out/'experiment.json').write_text(json.dumps(dict(experiment='h4_warm_start_smoke',initial_weight_sha256=WEIGHT_SHA,
        checkpoint_before_changes='62180c4',training_epochs=2,training_limit_seconds=1800,
        initial_schedule=['Learner-Blue/H4','Learner-Red/H4','Learner-Blue/Initial','Learner-Red/Initial',
                          'Learner-Blue/Self','Learner-Red/Self'],
        note='重みだけを初期化に使用。optimizer/replayの完全再開ではない。疎通であり性能比較ではない。'),ensure_ascii=False,indent=2))
    return config


if __name__=='__main__':prepare(Path(sys.argv[1]).resolve(),Path.cwd())
