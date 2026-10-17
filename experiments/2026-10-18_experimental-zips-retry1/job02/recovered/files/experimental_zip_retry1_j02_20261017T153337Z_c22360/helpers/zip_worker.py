"""Kaggle実ZIP専用。未変更Policyへ一度委譲し公式応答境界内で観測する。"""
import importlib
import os
from pathlib import Path
import random
import resource
import runpy
import sys
import time
from pool_data import read,save,sha

def main():
    assert sys.version_info[:2]==(3,10)
    dest,card_path=map(Path,sys.argv[1:]);card=read(card_path);seed=card['seed']
    os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4])
    import numpy as np
    import torch
    torch.set_num_threads(1)
    random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
    from logits_check import layout,inspect,hidden_tree,check_hidden_tree
    from ASRCAISim1.plugins.HandyRLUtility.util import map_r
    modules=['FinalAgent',card['opponent'].replace('/','.')]
    records={};instances={};scopes={}
    for package in modules:
        module=importlib.import_module(package)
        record=dict(called_functions={},factories=0,factory_seconds=0.,policies=[])
        records[package]=record
        if package in ('FinalAgent','FinalL50','MirrorAgent'):
            cls=importlib.import_module(package+'.R8ContestTorchNNSampleForHandyRL').R8ContestTorchNNSampleForHandyRL
            original_forward=cls.forward
            def forward(model,obs,state,seq_len=None,mask=None,original=original_forward,rec=record):
                answer=original(model,obs,state,seq_len,mask)
                rng_before=torch.get_rng_state()
                if not getattr(model,'_zip_state_checked',False):
                    state_dict=model.state_dict()
                    assert len(state_dict)==315 and all(x.device.type=='cpu' and bool(torch.isfinite(x).all()) for x in state_dict.values())
                    rec['state_dict_tensors']=len(state_dict);rec['state_dict_finite_cpu']=True
                    model._zip_state_checked=True
                arrays=map_r(obs,lambda x:x.detach().numpy().squeeze(0))
                hidden=map_r(answer['hidden'],lambda x:x.detach().numpy().squeeze(0))
                mapping=layout(arrays,model.action_space,model.model_config,model.entity_embeds)
                values,_=check_hidden_tree(hidden_tree(hidden))
                checked=inspect(answer['policy'].detach().numpy().squeeze(0).tolist(),mapping,values)
                assert checked['valid'] and checked['hidden_elements']==512 and sum(checked['counts'].values())==37
                rec['forward_calls']=rec.get('forward_calls',0)+1
                rec['last_forward']=dict(valid=True,hidden_elements=512,active_logits=37)
                assert torch.equal(rng_before,torch.get_rng_state()),'observer consumed RNG'
                return answer
            cls.forward=forward
        for name in ('getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy'):
            original=getattr(module,name)
            def called(*args,original=original,name=name,rec=record,package=package,**kwargs):
                started=time.perf_counter();answer=original(*args,**kwargs)
                rec['called_functions'][name]=rec['called_functions'].get(name,0)+1
                if name!='getUserPolicy':return answer
                policy=answer
                info=dict(policy_class=type(policy).__module__+'.'+type(policy).__qualname__,reset_calls=0,step_calls=0,cold_loads=0)
                info['module_sha256']=sha(Path(sys.modules[type(policy).__module__].__file__))
                info['model_none_at_factory']=getattr(policy,'model',None) is None
                rec['policies'].append(info);instances[id(policy)]=(package,info)
                reset,step=policy.reset,policy.step
                def observed_reset(*a,**kw):
                    result=reset(*a,**kw);info['reset_calls']+=1;return result
                def observed_step(*a,**kw):
                    cold=hasattr(policy,'model') and policy.model is None
                    result=step(*a,**kw);info['step_calls']+=1
                    if cold and policy.model is not None:info['cold_loads']+=1
                    return result
                policy.reset=observed_reset;policy.step=observed_step
                if hasattr(policy,'_static_mask_scope'):scopes[package]=policy._static_mask_scope
                rec['factories']+=1;rec['factory_seconds']+=time.perf_counter()-started
                return policy
            setattr(module,name,called)
    import src.fight as fight
    import src.validator as validator
    original_info=validator.make_match_info
    def fixed_info(*args,**kwargs):
        value=original_info(*args,**kwargs);value['seed']=seed;return value
    validator.make_match_info=fixed_info
    original_action=fight.wrap_get_action_from_obs
    times={c:[] for c in ('Red','Blue')};upper={c:[] for c in times};factory_charged=set();actual={c:{} for c in times}
    def measured(args,limit):
        assert limit==3.0
        color=args[-1];started=time.perf_counter();factory_cost=0.
        try:return original_action(args,limit)
        finally:
            for full_name in args[8]:
                if full_name.split('_')[0]!=color:continue
                policy=args[0].get(args[7](full_name))
                if policy is None:continue
                package,info=instances[id(policy)]
                actual[color][full_name]=dict(package=package,policy_class=info['policy_class'],module_sha256=info['module_sha256'])
                if package not in factory_charged:
                    factory_cost+=records[package]['factory_seconds'];factory_charged.add(package)
            # Observer work and first NN load are inside this physical interval.
            elapsed=time.perf_counter()-started
            times[color].append(elapsed);upper[color].append(elapsed+factory_cost)
    fight.wrap_get_action_from_obs=measured
    completed=False;failure=None
    try:
        sys.argv=['validate.py','--myagent-module-path','FinalAgent','--opponent-module-path',card['opponent'],
            '--color',card['color'],'--num-validation','1','--make-log','0','--time-out','3.0','--memory-limit','7.5','--result-dir',str(dest)]
        runpy.run_path('validate.py',run_name='__main__');completed=True
    except BaseException as exc:
        failure=type(exc).__name__+': '+str(exc);raise
    finally:
        save(dest/'metrics.json',dict(card=card,completed=completed,failure=failure,distribution_version='1.1.0',seed=seed,
            python_version=list(sys.version_info[:3]),python_executable=sys.executable,cpu_affinity=sorted(os.sched_getaffinity(0)),
            peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,torch_threads=torch.get_num_threads(),
            rng_seed_sources=['random','numpy','torch','simulator'],team_action_seconds=times,first_factory_inclusive_seconds=upper,
            measurement_boundary='official wrap_get_action_from_obs including observer; factory once per team',
            includes_first_model_load=True,model_warmup=False,policy_records=records,actual_policies=actual,
            static_mask_scope={n:s.evidence() for n,s in scopes.items()},performance_samples_added=0))

if __name__=='__main__':main()
