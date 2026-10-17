"""所有payloadの固定ソースにのみ、数値診断/期限/監査/終了処理を追加。stdlib。"""
import ast
from pathlib import Path
from io_utils import sha,save

def patch_sources(sample,expected):
    sample=Path(sample);records={}
    for name in ('train.py','worker.py','ReplayBuffer.py','envs/ASRC/ASRCAISim1.py'):
        path=sample/'handyrl'/name;source=path.read_text()
        if sha(path)!=expected[name]:raise ValueError('unexpected HandyRL source: '+name)
        if name=='train.py':
            from patch_training import patch
            source=patch(source)
        tree=ast.parse(source)
        if name=='train.py':
            tree.body[0:0]=ast.parse('from pool_hooks import can_step,trainer_loop\nimport threading').body
            trainer=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Trainer')
            init=next(n for n in trainer.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
            init.body[0:0]=ast.parse('''self.pool_release=threading.Event()
self.pool_consumed=threading.Event()
self.pool_stop=threading.Event()
self.pool_finished=threading.Event()
self.pool_clock=None''').body
            train=next(n for n in trainer.body if isinstance(n,ast.FunctionDef) and n.name=='train')
            train.body[0:0]=ast.parse('if not can_step(self):\n    return').body
            loop=next(n for n in train.body if isinstance(n,ast.While))
            loop.test=ast.BoolOp(op=ast.And(),values=[ast.parse('can_step(self)',mode='eval').body,loop.test])
            step=next(i for i,n in enumerate(loop.body) if isinstance(n,ast.Expr) and ast.unparse(n)=='self.optimizer.step()')
            loop.body[step:step]=ast.parse('if not can_step(self):\n    break').body
            run=next(n for n in trainer.body if isinstance(n,ast.FunctionDef) and n.name=='_run_unchecked')
            run.body=ast.parse('return trainer_loop(self)').body
        elif name=='worker.py':
            tree.body[0:0]=ast.parse('from pool_hooks import worker_ready,record_weight,initialize').body
            worker=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Worker')
            init=next(n for n in worker.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
            env_index=next(i for i,n in enumerate(init.body) if isinstance(n,ast.Assign) and ast.unparse(n).startswith('self.env = make_env('))
            init.body[env_index:env_index]=ast.parse("initialize(self.args['custom_classes'])").body
            worker.body+=ast.parse('def pool_ready(self):\n    return worker_ready(self)').body
            load=next(n for n in worker.body if isinstance(n,ast.FunctionDef) and n.name=='load_weight')
            ret=next(n for n in load.body if isinstance(n,ast.Return))
            if ast.unparse(ret.value)!='model':raise ValueError('weight load return changed')
            ret.value=ast.parse('record_weight(self,policyName,weight_id,model)',mode='eval').body
            run=next(n for n in worker.body if isinstance(n,ast.FunctionDef) and n.name=='run')
            calls=[n for n in run.body if isinstance(n,ast.Expr) and ast.unparse(n)=='ray.actor.exit_actor()']
            if len(calls)!=1:raise ValueError('worker shutdown contract changed')
            run.body.remove(calls[0])
        elif name=='envs/ASRC/ASRCAISim1.py':
            tree.body[0:0]=ast.parse('from ASRCAISim1.core import nljson').body
            cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Environment')
            init=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
            override=next(n for n in init.body if isinstance(n,ast.FunctionDef) and n.name=='overrider')
            override.body[0:0]=ast.parse('if isinstance(config,nljson):\n    config=config()').body
            index=next(i for i,n in enumerate(override.body) if isinstance(n,ast.If) and ast.unparse(n.test)=="'seed' in config['Manager']")
            central=ast.parse("if '_pool_generation_seed' in config['Manager']:\n    config['Manager']['seed']=config['Manager']['_pool_generation_seed']").body[0]
            central.orelse=[override.body[index]];override.body[index]=central
        else:
            tree.body[0:0]=ast.parse('from pool_hooks import replay_note,replay_report').body
            base=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='ReplayBuffer')
            base.body+=ast.parse('def pool_report(self):\n    return replay_report(self)').body
            for cls in [n for n in tree.body if isinstance(n,ast.ClassDef) and n.name in ('DefaultReplayBuffer','PrioritizedReplayBuffer')]:
                method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='add_episodes_sub')
                method.body[0:0]=ast.parse('replay_note(self,ep)').body
        header='\n'.join(line for line in source.splitlines()[:20] if line.startswith('#'))
        new=header+'\n'+ast.unparse(ast.fix_missing_locations(tree))+'\n';ast.parse(new);path.write_text(new)
        records[name]=dict(before=expected[name],after=sha(path))
    save(sample.parent/'patch_manifest.json',records)
    return records
