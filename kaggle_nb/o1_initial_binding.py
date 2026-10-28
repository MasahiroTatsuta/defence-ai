"""O1初期重みの二重ロードを同一の固定R0へ束縛する（stdlibのみ）。"""
import copy


def validate_initial_binding(config, expected_initial):
    if not isinstance(expected_initial,str) or not expected_initial.endswith('/initial/model.pth'):
        raise ValueError('専用R0 initial/model.pthの絶対/テンプレート参照が必要')
    learner=config['policy_config']['Learner']
    if learner['model_class']!='PoolStrictModel' or learner['initial_weight']!=expected_initial:
        raise ValueError('MatchMaker initial_weightが固定R0を上書きする設定')
    # 固定C0相手の経路はbindingとadapterで管理し、Learner初期重みへ転用しない。
    if config['policy_config']['FrozenL50']['initial_weight'] is not None:
        raise ValueError('固定相手へ学習者の初期重みを注入しない')
    return True


def bind_initial_weight(config, expected_initial='{RUNTIME}/initial/model.pth'):
    result=copy.deepcopy(config)
    result['policy_config']['Learner']['initial_weight']=expected_initial
    validate_initial_binding(result,expected_initial)
    return result
