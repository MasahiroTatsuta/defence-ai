"""構築前NN設定の復元。出力層が追加済みのmodel.model_configを再投入しない。"""
import copy


def constructor_config(pristine, captured):
    if not isinstance(pristine, dict) or not isinstance(captured, dict):
        raise ValueError('model configs must be dictionaries')
    if not all(key in pristine for key in ('actor','critic','use_lstm')):
        raise ValueError('incomplete pristine architecture')
    config = copy.deepcopy(pristine)
    # 構築時にLearnerが付けるruntime情報だけを引き継ぐ。
    for key in ('custom_classes','auxiliary_task_truth_space'):
        if key not in captured:
            raise ValueError('missing captured runtime constructor metadata: '+key)
        config[key] = copy.deepcopy(captured[key])
    return config
