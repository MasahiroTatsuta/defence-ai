"""Kaggle-only independent checkpoint/base audit. Not a full training acceptance gate.

Real-loss, rollout/teacher/seed, environment and all-API recovery checks are separate
requirements. A good state_dict cannot substitute for those checks.
"""
import hashlib,json,sys
from pathlib import Path


def read(path):return json.loads(Path(path).read_bytes())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def selected_checkpoint(folder,mode,recorded_folder=None):
    folder=Path(folder);report=read(folder/'arm_report.json');end=read(folder/'process_end.json')
    clock=read(folder/'clock.json');config=read(folder/'config.json');pool=config['pool']
    assert mode in ('smoke','main') and pool['mode']==mode
    assert report['status']=='finished' and report['normal_shutdown'] and end['normal_shutdown']
    assert report['optimizer_updates']>=(32 if mode=='smoke' else 1000)
    assert report['completed_matches']>=(8 if mode=='smoke' else 16)
    if mode=='smoke':assert report['completed_matches']==report['issued_matches']==8
    assert pool['seconds']==(900 if mode=='smoke' else 7200)
    assert abs(clock['deadline']-clock['t0']-pool['seconds'])<1e-6
    records=[json.loads(s) for s in (folder/'checkpoints.jsonl').read_text().splitlines() if s]
    eligible=[r for r in records if r['eligible'] and 0<=r['elapsed_seconds']<=pool['seconds']]
    assert eligible,'no complete checkpoint inside the fixed training window'
    chosen=max(eligible,key=lambda r:(r['elapsed_seconds'],r['epoch']))
    path=Path(chosen['path']).resolve()
    if recorded_folder is not None:path=(folder/Path(chosen['path']).relative_to(recorded_folder)).resolve()
    assert path.is_relative_to(folder.resolve()) and path.is_file(),'last eligible checkpoint missing; no fallback selection'
    assert sha(path)==chosen['sha256'] and read(path.with_suffix('.json'))==chosen
    assert chosen['optimizer_updates']>=(32 if mode=='smoke' else 1000)
    return path,chosen,report


def check(folder,mode,initial_path,contract_path,package_name,recorded_folder=None):
    assert sys.platform=='linux' and sys.version_info[:2]==(3,10)
    import copy,importlib,cloudpickle,torch
    from ASRCAISim1.plugins.HandyRLUtility.distribution import getActionDistributionClass
    assert torch.__version__.split('+')[0]=='2.7.0'
    torch.set_num_threads(1)
    folder=Path(folder);contract=read(contract_path)
    assert contract['status']=='passed' and contract['base_state_tensors']==315 and contract['wrapper_state_tensors']==339
    assert sha(initial_path)==contract['initial_checkpoint_sha256']
    initial=torch.load(initial_path,map_location='cpu',weights_only=True)
    path,chosen,report=selected_checkpoint(folder,mode,recorded_folder)
    final=torch.load(path,map_location='cpu',weights_only=True)
    assert set(final)==set(initial) and len(final)==339
    frozen=[];changed=[]
    for key,value in final.items():
        before=initial[key]
        assert value.shape==before.shape and value.dtype==before.dtype and bool(torch.isfinite(value).all()),key
        if key.startswith('base.'):
            assert torch.equal(value,before),'frozen base changed: '+key
            frozen.append(key)
        elif not torch.equal(value,before):changed.append(key)
    assert len(frozen)==315 and changed
    spaces,actions,_=cloudpickle.loads((folder/'spaces.pkl').read_bytes())
    package=importlib.import_module(package_name)
    Wrapper=importlib.import_module(package_name+'.residual_model').SwitchResidualModel
    pristine=read(Path(package.__file__).parent/'model_config.json')
    config=read(folder/'config.json')['policy_config']['Learner']['model_config']
    assert config==pristine
    critic_order=list(config['critic'])
    model=Wrapper(spaces,actions,getActionDistributionClass(actions),copy.deepcopy(config))
    model.load_state_dict(final,strict=True);model.eval()
    assert not model.base.training and all(not p.requires_grad for p in model.base.parameters())
    assert sum(p.numel() for p in model.trainable_parameters())==contract['trainable_parameters']
    optimizer=torch.load(folder/'optimizer-latest.pt',map_location='cpu',weights_only=True)
    ids=[i for g in optimizer['param_groups'] for i in g['params']]
    assert len(ids)==len(set(ids))==len(list(model.trainable_parameters()))
    assert set(optimizer['state'])<=set(ids)
    for state in optimizer['state'].values():
        for value in state.values():
            if isinstance(value,torch.Tensor):assert bool(torch.isfinite(value).all())
    return dict(status='checkpoint_and_frozen_base_passed_other_gates_pending',mode=mode,
        selected_checkpoint=chosen,training_report=report,initial_sha256=sha(initial_path),
        base_all_315_tensors_exact=True,changed_adapter_tensors=changed,
        context_critic_order=critic_order,strict_CPU_reload=True,trainable_parameters=contract['trainable_parameters'],
        optimizer_only_adapter_parameter_slots=True,performance_samples_added=0,
        remaining=['real fixed-batch loss/gradient audit','all rollout/opponent/seed/teacher audit','environment/quota and all-API recovery'])


if __name__=='__main__':
    folder,mode,initial,contract,package,out,*recorded=sys.argv[1:]
    Path(out).write_text(json.dumps(check(folder,mode,initial,contract,package,recorded[0] if recorded else None),indent=2)+'\n')
