"""Kaggle専用。実HandyRL環境で両陣営の全H4行動を元Policyと照合。Rayは起動しない。"""
import copy
import hashlib
import json
import os
from pathlib import Path
import random
import sys
import time
import numpy as np
import torch
import yaml
import H4
from h4_bridge import FrozenH4Model,register,policy_args
from strict_start import StrictStartModel
from mixed_matchmaker import H4SmokeMatchMaker
from handyrl.model import ModelWrapper
from handyrl.envs.ASRC.ASRCAISim1 import Environment
from ASRCAISim1.plugins.HandyRLUtility.distribution import getActionDistributionClass
from main import custom_classes
from prepare_training import WEIGHT_SHA
from episode_audit import native


def main(config_path,color):
    out=config_path.parent;dest=out/('preflight_'+color+'.json');report=dict(status='running',learner_color=color)
    started=time.monotonic()
    try:
        assert not torch.cuda.is_available(),'preflight is CPU only'
        os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4]);torch.set_num_threads(1)
        seed=26092801 if color=='Blue' else 26092802
        random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
        config=yaml.safe_load(config_path.read_text());register()
        args=copy.deepcopy(config['env_args']);args.update(teams=['Blue','Red'],policy_config=copy.deepcopy(config['policy_config']),id=0)
        args['env_config']['cwd']=str(Path.cwd());args['env_config']['additionalInitializer']=register
        args['env_config']['config'].append(dict(Manager=dict(seed=seed)))
        report['stage']='environment_construct'
        env=Environment(args)
        simulator_seed=env.env.getManagerConfig()()['seed']
        assert simulator_seed==seed+1, 'unexpected worker seed offset'
        report.update(stage='match_reset',seed=seed,simulator_seed=simulator_seed)
        maker=H4SmokeMatchMaker(dict(config['match_maker_args'],policy_config=config['policy_config']))
        maker.smoke_match_index=0 if color=='Blue' else 1
        match=maker.makeNextMatch('preflight',0);env.setMatch(match);env.reset()
        assert match['teams'][color]['Policy']=='Learner' and match['teams'][color]['Weight']==-1
        initial=Path(config['policy_config']['Learner']['initial_weight']);assert hashlib.sha256(initial.read_bytes()).hexdigest()==WEIGHT_SHA
        report['stage']='model_load'
        models={}
        for name,cls in (('Learner',StrictStartModel),('H4',FrozenH4Model)):
            pc=env.policy_config[name];model_config=copy.deepcopy(pc.get('model_config',{}))
            model_config.update(custom_classes=custom_classes,auxiliary_task_truth_space=pc['auxiliary_task_truth_space'])
            model=cls(pc['observation_space'],pc['action_space'],getActionDistributionClass(pc['action_space']),model_config)
            if name=='Learner':model.load_state_dict(torch.load(initial,map_location='cpu',weights_only=True),strict=True)
            model.eval();models[name]=ModelWrapper(model)
        reference=H4.getUserPolicy(policy_args());hidden={};counts={'Learner':0,'H4':0};steps=0
        report['stage']='match_loop'
        while not env.terminal():
            actions={p:None for p in env.players()}
            for p in env.turns():
                name=env.policy_map[p];assert name in models
                if p not in hidden:hidden[p]=models[name].init_hidden()
                obs=env.observation(p);outputs=models[name].inference(obs,hidden[p]);hidden[p]=outputs.get('hidden')
                action=models[name].get_action_dist(outputs['policy'],env.legal_actions(p)).sample(False,None)
                if name=='H4':
                    full_name,_=env.player_list[p]
                    expected=reference.step(obs,0.,False,None,full_name,env.observation_space(p),env.action_space(p))
                    assert action==expected,'H4 adapter diverged from frozen Policy'
                assert env.action_space(p).contains(action)
                actions[p]=action;counts[name]+=1
            env.step(actions);steps+=1
            if steps>3000:raise RuntimeError('preflight step budget exceeded')
        assert min(counts.values())>0 and steps>0
        report.update(status='passed',stage='complete',seed=seed,steps=steps,policy_calls=counts,all_h4_actions_equal=True,
                      initial_weight_sha256=WEIGHT_SHA,match_info=match,outcome=env.outcome(),score=env.score(),
                      note='学習環境への接続確認。提出の3秒検査・性能評価ではない。')
    except Exception as exc:
        report.update(status='failed',reason=str(exc));raise
    finally:
        report['elapsed_seconds']=time.monotonic()-started
        dest.write_text(json.dumps(native(report),ensure_ascii=False,indent=2,allow_nan=False))
        print(report['status'],color,report['elapsed_seconds'],flush=True)


if __name__=='__main__':main(Path(sys.argv[1]).resolve(),sys.argv[2])
