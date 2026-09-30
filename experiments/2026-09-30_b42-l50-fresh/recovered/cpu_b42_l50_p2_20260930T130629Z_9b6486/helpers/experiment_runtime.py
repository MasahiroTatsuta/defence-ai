"""実験時だけ元のクラス/Policyを計測。重み・学習観測・提出ファイルは変更しない。"""
import copy
import gzip
import hashlib
import math
from pathlib import Path
import time

from guard_core import Guard,apply_guard
from threshold_core import apply_threshold
from trace_io import ReferenceNormalizer,encoded,native,save


def plain(value):
    if callable(value):return plain(value())  # nljson
    return native(value)


class Runtime:
    def __init__(self,dest,variant,recorder):
        assert variant in ('A','D')
        self.variant=variant;self.dest=Path(dest);self.recorder=recorder
        self.guard=Guard();self.views={};self.pending={};self.calls=0
        self.normalizer=ReferenceNormalizer();self.normalizer.ids=recorder.ids
        self.stream=gzip.open(self.dest/'decisions.jsonl.gz','wb',compresslevel=1)
        self.digest=hashlib.sha256();self.frames=0;self.size=0;self.seconds=0.
        self.return_actions=0;self.changed_actions=0;self.mws_priority_actions=0

    def reset_policy(self):
        self.guard.reset();self.pending.clear();self.calls=0

    def observe(self,agent,observation):
        started=time.perf_counter()
        parents=list(agent.parents.values());assert len(parents)==1
        parent=parents[0]
        if not parent.isAlive():return
        assert agent.maxFriendNum==4 and agent.dstAz_relative
        # 本体と同じ順序。元のmakeObsが既に取得したourObservables/ourMotionだけを読む。
        own=parent.getFullName()
        shared=parent.observables.at_p('/shared/fighter')
        names=[own]+[name for name,_ in shared.items() if name!=own]
        assert len(names)==len(agent.ourMotion)==len(agent.ourObservables)==5
        friends={}
        for name,obs,motion in zip(names,agent.ourObservables,agent.ourMotion):
            alive=bool(plain(obs.at('isAlive')))
            friends[name]=dict(alive=alive,initial_missiles=int(plain(obs.at_p('/spec/weapon/numMsls'))),
                pos=plain(motion.pos()) if alive else None,vel=plain(motion.vel()) if alive else None)
        escorts=[n for n,v in friends.items() if v['initial_missiles']==0]
        assert len(escorts)==1,'missing or ambiguous shared escort'
        escort=escorts[0]
        bearing=None
        if friends[escort]['alive']:
            delta=[a-b for a,b in zip(friends[escort]['pos'],friends[own]['pos'])]
            local=agent.ourMotion[0].dirPtoH(delta,[0.,0.,0.],'FSD',False)
            bearing=math.atan2(float(local[1]),float(local[0]))
        view=dict(time=float(agent.manager.getElapsedTime()),parent=own,friends=friends,
            mws_count=len(agent.mws[0]),escort_bearing=bearing,turn_table=plain(agent.turnTable),
            enemy_tracks=[plain(t.to_json()) for t in agent.lastTrackInfo],
            friend_features=plain(observation['friend']),parent_features=plain(observation['parent']),
            observation_mask=plain(observation['observation_mask']),action_mask=plain(observation['action_mask']))
        # 非有限値/欠損は明示的に拒否し、学習観測そのものは変更しない。
        encoded(view)
        self.views[agent.getFullName()]=view
        self.seconds+=time.perf_counter()-started

    def after_policy(self,action,done,name,space):
        if done:return action
        view=self.views[name]
        if self.pending and any(r['time']!=view['time'] for r in self.pending.values()):raise ValueError('unflushed decision frame')
        if name in self.pending:raise ValueError('duplicate policy action')
        original=copy.deepcopy(action);result=action;plan=None;reason='baseline' if self.variant=='A' else 'evasion_off'
        if self.variant=='B':
            plan=self.guard.decide(self.views.values(),view['time'])
            result,reason=apply_guard(action,view,plan)
        elif self.variant=='D':
            result,reason=apply_threshold(action)
        if not space.contains(result):raise ValueError('candidate action outside unchanged action space')
        changed=native(original)!=native(result)
        if changed:
            field='shotThreshold' if self.variant=='D' else 'turn'
            a=copy.deepcopy(original);a[0][field]=result[0][field];assert native(a)==native(result)
        self.pending[name]=dict(time=view['time'],variant=self.variant,observation=copy.deepcopy(view),
            original_action=native(original),applied_action=native(result),guard=copy.deepcopy(plan),
            reason=reason,changed=changed,gates={},deploy_seen=False)
        self.calls+=1;self.return_actions+=reason=='return_to_escort';self.changed_actions+=changed
        self.mws_priority_actions+=reason=='mws_priority'
        return result

    def begin_deploy(self,agent,action):
        record=self.pending[agent.getFullName()]
        assert not record['deploy_seen'] and native(action)==record['applied_action']
        assert record['time']==float(agent.manager.getElapsedTime())
        record['deploy_seen']=True
        act=action[0];target=int(act['target'])-1
        record['selected_target']=plain(agent.lastTrackInfo[target].to_json()) if 0<=target<len(agent.lastTrackInfo) else None
        record['gate_limits']=dict(max_simultaneous=agent.maxSimulShot,
            shot_interval=float(agent.shotIntervalTable[act['shotInterval']]),
            shot_threshold=float(agent.shotThresholdTable[act['shotThreshold']]))

    def tap(self,agent,key,value):
        gates=self.pending[agent.getFullName()]['gates']
        if key in gates:raise ValueError('gate evaluated twice: '+key)
        gates[key]=plain(value)
        return value  # 比較値を変更しない。乱数/射撃APIを再実行しない。

    def flush(self,action_time,actions):
        started=time.perf_counter()
        assert self.views,'no instrumented agent observations'
        expected={name for name,action in actions.items() if name in self.views and action is not None}
        assert set(self.pending)==expected,'policy/diagnostic action mismatch'
        assert all(r['time']==action_time and r['deploy_seen'] for r in self.pending.values())
        assert sum(r['reason']=='return_to_escort' for r in self.pending.values())<=1
        assert all('fire_accepted' in r['gates'] for r in self.pending.values())
        for r in self.pending.values():
            r['not_evaluated_gates']=[k for k in ('target_requested','track_available','launchable','simultaneous_ok','r_norm','range_ok','elapsed_since_shot','interval_ok') if k not in r['gates']]
        line=encoded(self.normalizer.normalize(dict(time=action_time,agents=self.pending)))+b'\n'
        if self.size+len(line)>128*1024**2:raise RuntimeError('decision trace exceeds 128 MiB')
        self.stream.write(line);self.stream.flush();self.digest.update(line);self.size+=len(line);self.frames+=1
        self.pending={};self.seconds+=time.perf_counter()-started

    def close(self,completed):
        self.stream.close()
        result=dict(completed=completed,variant=self.variant,frames=self.frames,uncompressed_bytes=self.size,
            sha256=self.digest.hexdigest(),policy_calls=self.calls,return_actions=self.return_actions,
            changed_actions=self.changed_actions,mws_priority_actions=self.mws_priority_actions,
            recording_seconds=self.seconds,canonicalization_version=2,
            note='Only evaluated shot gates logged; absent gates are short-circuited, not false. Policy wrapper including guard is timed.')
        save(self.dest/'decision_manifest.json',result)
        save(self.dest/'decision_coordinate_ids.json',self.normalizer.mapping())
        return result


def install(runtime):
    import importlib
    from instrument_deploy import install_deploy
    module=importlib.import_module('SubmissionAgent')
    agent_module=importlib.import_module('SubmissionAgent.R8ContestPyAgentSample01')
    agent=agent_module.R8ContestPyAgentSample01
    observe=agent.makeObs
    def observed(self):
        answer=observe(self);runtime.observe(self,answer);return answer
    agent.makeObs=observed
    counts=install_deploy(agent_module,runtime)
    original_step=module.CpuPolicy.step;original_reset=module.CpuPolicy.reset
    def stepped(self,observation,reward,done,info,name,observation_space,action_space):
        action=original_step(self,observation,reward,done,info,name,observation_space,action_space)
        return runtime.after_policy(action,done,name,action_space)
    def reset(self):
        original_reset(self);runtime.reset_policy()
    module.CpuPolicy.step=stepped;module.CpuPolicy.reset=reset
    if runtime.variant=='C':
        original_config=module.getUserAgentModelConfig
        def config(args=None):
            result=original_config(args);assert result['use_override_evasion'] is True
            result['use_override_evasion']=False;return result
        module.getUserAgentModelConfig=config
    return counts
