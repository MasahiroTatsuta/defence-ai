"""同一Learner-50・同一更新設定で2つの独立した学習設定を生成。"""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import yaml
from prepare_training import prepare,WEIGHT_SHA

ARMS={'A_control':'control','B_h4':'h4_half'}
SECONDS=10800
SEED=26092810


def normalized(config):
    result=copy.deepcopy(config)
    result['save_dir']='<arm>/training'
    result['policy_config']['Learner']['initial_weight']='<arm>/Learner-50.pth'
    result['match_maker_args']['comparison_mode']='<mode>'
    return result


def main(out,sample):
    assert hashlib.sha256((out/'Learner-50.pth').read_bytes()).hexdigest()==WEIGHT_SHA
    configs={}
    for arm,mode in ARMS.items():
        dest=out/arm;dest.mkdir()
        shutil.copy2(out/'Learner-50.pth',dest/'Learner-50.pth')
        config=prepare(dest,sample)
        config['train_args']['Learner'].update(epochs=-1,time_limit=SECONDS,seed=SEED)
        config['match_maker_args'].update(match_maker_class='ComparisonMatchMaker',comparison_mode=mode,
                                        comparison_seed=SEED,seed=SEED)
        config['env_args']['env_config']['config'].append(dict(Manager=dict(seed=SEED)))
        (dest/'training_config.yaml').write_text(yaml.safe_dump(config,sort_keys=False))
        (dest/'experiment.json').write_text(json.dumps(dict(experiment='h4_gpu_comparison',arm=arm,mode=mode,
            initial_weight_sha256=WEIGHT_SHA,seed=SEED,target_seconds=SECONDS,checkpoint_before_changes='0919164',
            selection='last_numbered_checkpoint_after_normal_time_limit',full_resume=False),indent=2))
        configs[arm]=config
    assert normalized(configs['A_control'])==normalized(configs['B_h4'])
    print('Prepared A_control and B_h4; only paths/opponent mode differ.',flush=True)


if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path.cwd())
