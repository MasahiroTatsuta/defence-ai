"""Agentの観測ログと、評価Callbackイベントを別streamに保存。判断へ戻さない。"""
import ast,hashlib,json
from pathlib import Path
from instrument import function,transform
from stage_io import Stream
from codec import digest,rng


class Probe:
    def __init__(self,dest,mode):
        self.mode=mode;self.agent=Stream(Path(dest)/'legal_agent.jsonl.xz',4*1024**2)
        self.external=Stream(Path(dest)/'external_events.jsonl.xz',4*1024**2)
        self.manager=None;self.current={};self.counts={'deploy':0,'sensor_views':0,'Shot':0,'Hit':0,'deploy_RNG_checks':0,'sensor_logger_RNG_checks':0}

    def capture(self,name,value):
        self.current[name]=value.item() if hasattr(value,'item') else value
        return value

    def begin(self,fighter,action,tracks):
        selected=action['target']-1
        self.current=dict(kind='deploy',fighter=fighter,action=dict(action),launchable=None,simultaneous_ok=None,RNorm=None,
                          range_ok=None,elapsed_since_last=None,cooldown_ok=None,
                          observed_target_uuid=str(tracks[selected].truth) if 0<=selected<len(tracks) else None)

    def done(self,target,flying,interval,threshold,obs):
        row=dict(self.current,filtered_target=int(target)+1,flying_own_missiles=int(flying),interval=float(interval),threshold=float(threshold),
                 remaining_ammo=int(obs.at_p('/weapon/remMsls')()),time=float(self.manager.getElapsedTime()))
        self.agent.write(row);self.counts['deploy']+=1

    def install(self,module):
        klass=module.R8ContestPyAgentSample01
        if self.mode!='measured':return
        source=Path(module.__file__).read_text();original=function(source);patched=transform(original)
        ns=dict(vars(module),_d1_value=self.capture,_d1_begin=self.begin,_d1_done=self.done)
        exec(compile(ast.Module(body=[patched],type_ignores=[]),module.__file__+'::D1','exec'),ns)
        patched_deploy=ns['deploy'];previous=klass.makeObs;probe=self
        def deploy(self,*args,**kwargs):
            before=digest(rng());value=patched_deploy(self,*args,**kwargs)
            assert digest(rng())==before,'deploy/telemetry changed Python/numpy/torch RNG'
            probe.counts['deploy_RNG_checks']+=1
            return value
        klass.deploy=deploy
        def makeObs(self,*args,**kwargs):
            value=previous(self,*args,**kwargs)
            before=digest(rng())
            views=[]
            for i,(obs,motion) in enumerate(zip(self.ourObservables,self.ourMotion)):
                alive=bool(obs.at('isAlive')())
                sensor=obs.contains_p('/sensor');has=obs.contains_p('/sensor/mws/track')
                views.append(dict(index=i,source='parent_observation' if i<len(self.parents) else 'shared/fighter',alive=alive,
                    sensor_keys=[str(k) for k,v in obs.at('sensor').items()] if sensor else None,
                    MWS_count=sum(1 for _ in obs.at_p('/sensor/mws/track')) if has else None,
                    position=[float(x) for x in motion.pos()] if alive else None,
                    initial_missiles=int(obs.at_p('/spec/weapon/numMsls')()),
                    rcs=float(obs.at_p('/spec/stealth/rcsScale')()) if obs.contains_p('/spec/stealth/rcsScale') else None))
            probe.agent.write(dict(kind='sensor_views',time=float(probe.manager.getElapsedTime()),views=views));probe.counts['sensor_views']+=1
            assert digest(rng())==before,'sensor logger changed RNG'
            probe.counts['sensor_logger_RNG_checks']+=1
            return value
        klass.makeObs=makeObs

    def register(self,manager):
        self.manager=manager
        accessor=manager.getRuler()().manager
        from ASRCAISim1.core import Fighter,Entity
        def record(kind,args):
            row=dict(kind=kind,time=float(manager.getElapsedTime()),raw=args())
            if kind=='Hit':
                weapon=Entity.from_json(args['wpn']);target=Entity.from_json(args['tgt'])
                row.update(weapon=weapon.getFullName(),weapon_team=weapon.getTeam(),target=target.getFullName(),target_team=target.getTeam())
            row['fighters']=[dict(name=f.getFullName(),team=f.getTeam(),alive=bool(f.isAlive()),remaining=int(f.remMsls))
                for f in [ref() for ref in manager.getAssets(lambda a:isinstance(a,Fighter))]]
            self.external.write(row);self.counts[kind]+=1
        accessor.addEventHandler('Shot',lambda args:record('Shot',args))
        accessor.addEventHandler('Hit',lambda args:record('Hit',args))

    def close(self,dest):
        data=dict(mode=self.mode,counts=self.counts,legal_agent=self.agent.close(),external_events=self.external.close(),
                  external_events_used_for_Agent_decisions=False,extra_native_shot_gate_evaluations=0)
        (Path(dest)/'probe_manifest.json').write_text(json.dumps(data,indent=2)+'\n')
