"""Prepare text-only overlay of verified Source497. Does not launch or publish.

Old Source, fixed opponents, reward/UPGO/replay mathematics remain unchanged.
GPU environment/real-loss checks and native12 must pass before this is runnable.
"""
import ast,hashlib,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha

SOURCE=ROOT/'experiments/2026-11-02_pmix-gpu2-release/bundles/pmix_sources_input.zip'
SOURCE_SHA='4795a9a72138d883ffadf16f53f6bf9be1b176caa37228a62364e841d705f767'


def replace_once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def build(dest):
    assert sha(SOURCE)==SOURCE_SHA
    seeds=read(HERE/'seed_binding.json')['reserved_ranges']
    spec=read(HERE/'protocol.json')
    files={};origins={}
    with zipfile.ZipFile(SOURCE) as z:
        for name in ('helpers/pool_models.py','helpers/pool_hooks.py','helpers/launch_arm.py','helpers/retention.py','repo/handyrl/train.py'):
            original=z.read(name);text=original.decode();origins[name]=hashlib.sha256(original).hexdigest()
            if name=='helpers/pool_models.py':
                text=replace_once(text,'class PoolStrictModel(R8ContestTorchNNSampleForHandyRL):',
                    'from residual_model import SwitchResidualModel\n\nclass PoolStrictModel(SwitchResidualModel):')
                text=replace_once(text,'        super().__init__(*args,**kwargs)',
                    "        # Training construction preserves CUDA RNG as well as CPU RNG.\n"
                    "        with torch.random.fork_rng(devices=list(range(torch.cuda.device_count()))):\n"
                    "            super().__init__(*args,base_model_class=R8ContestTorchNNSampleForHandyRL,**kwargs)")
            elif name=='helpers/pool_hooks.py':
                text=replace_once(text,'self.num_returned_episodes==4','self.num_returned_episodes==8')
                text=replace_once(text,'self.num_returned_episodes!=4','self.num_returned_episodes!=8')
                text=replace_once(text,'                    self.update();self.shutdown_flag=True;self.trainer.pool_stop.set();self.trainer.pool_consumed.set()',
                    "                    if getattr(self,'pool_published_steps',-1)<self.trainer.steps:self.update()\n"
                    "                    self.shutdown_flag=True;self.trainer.pool_stop.set();self.trainer.pool_consumed.set()")
                text=replace_once(text,'        def update_model(self,state,steps):atomic_checkpoint(self,state,steps)',
                    "        def update_model(self,state,steps):\n"
                    "            atomic_checkpoint(self,state,steps);self.pool_published_steps=steps")
                # Four learner aircraft per match is unchanged; do not replace this multiplier.
                assert 'expected=4*self.num_returned_episodes' in text
            elif name=='helpers/launch_arm.py':
                text=replace_once(text,"health['completed']==4","health['completed']==8")
                text=replace_once(text,"report['completed_matches']!=4","report['completed_matches']!=8")
            elif name=='helpers/retention.py':
                text=replace_once(text,'RESERVE=64*1024**2','RESERVE=16*1024**2')
                text=replace_once(text,'        keep=set(reports[:4]+reports[-2:])',
                    "        keep=set(reports) if read(arm/'config.json')['pool']['mode']=='smoke' else set(reports[:4]+reports[-2:])")
            else:
                text=replace_once(text,'self.params = list(self.model.parameters())',
                                  'self.params = [p for p in self.model.parameters() if p.requires_grad]')
            ast.parse(text,feature_version=(3,10));files[name]=text.encode()
        for mode in ('smoke','main'):
            name=mode+'/Pmix/config.json';original=z.read(name);cfg=json.loads(original)
            origins[name]=hashlib.sha256(original).hexdigest()
            seed=seeds['training_'+mode][0]
            seconds=900 if mode=='smoke' else spec['training_seconds']
            cfg['pool'].update(seed=seed,max_issued=len(seeds['training_'+mode]),seconds=seconds,smoke_rollouts=8)
            cfg['match_maker_args'].update(seed=seed,pool=dict(cfg['pool']))
            cfg['train_args']['Learner'].update(seed=seeds['adapter_initialization'][0],
                r1_replay_seed=seeds['adapter_initialization'][0],time_limit=seconds)
            assert cfg['train_args']['Learner']['default_lr']==spec['learning_rate']
            assert cfg['policy_config']['Learner']['model_class']=='PoolStrictModel'
            files[name]=(json.dumps(cfg,indent=2)+'\n').encode()
    files['helpers/residual_model.py']=(HERE/'residual_model.py').read_bytes()
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=False)
    for n,data in files.items():
        p=dest/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    result=dict(status='overlay_prepared_NOT_launch_ready',source497_sha256=SOURCE_SHA,
                original_sha256=origins,overlay_sha256={n:hashlib.sha256(b).hexdigest() for n,b in files.items()},
                base='frozen R0 loaded through verified initial wrapper checkpoint',opponent_schedule='Pmix unchanged',
                smoke_matches=8,smoke_updates=32,main_seconds=7200,
                algorithm_seed=seeds['adapter_initialization'][0],
                shared_seed_domains=['adapter CPU initialization','learner initialization','deterministic replay sampler'],
                required_before_POST=['native12 all raw independent gate','GPU runtime/Input/Source fixed','GPU quota and lease',
                                      'real fixed-batch loss+adapter gradients+frozen base audit','dedicated one-arm runner and all-output controller'])
    save(dest/'overlay_manifest.json',result)
    return result


if __name__=='__main__':
    import sys
    report=build(Path(sys.argv[1]));print(json.dumps(dict(status=report['status'],files=len(report['overlay_sha256']))))
