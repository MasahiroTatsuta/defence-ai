"""NN observation route only. Original physical deploy and Agent buffers remain intact."""
import copy
import importlib
import time
from pathlib import Path
from channel_core import feedback, selected_history
from shared_runtime import SharedRuntime as OriginalRuntime, install as original_install
from shadow_runtime import JsonStream
from trace_io import native, save
from experiment_runtime import plain
from snapshot_core import fingerprint
from logits_check import encode_array


class SharedRuntime(OriginalRuntime):
    def __init__(self,dest,recorder,mode,rng_digest,own_color):
        super().__init__(dest,recorder,mode,rng_digest,own_color)
        self.channel_mode = __import__('json').loads((Path(dest)/'channel_mode.json').read_text())
        assert self.channel_mode in ('A','TF2S','TF2F')
        assert mode == ('A' if self.channel_mode == 'A' else 'TF2')
        self.channel_history, self.channel_pending = {}, {}
        self.channel_stream = JsonStream(Path(dest)/'channel.jsonl.gz')
        self.channel_seconds, self.channel_step_seconds = [], 0.
        self.channel_changes, self.channel_first_change = 0, None

    def reset_policy(self):
        super().reset_policy()
        self.channel_history.clear()

    def begin_deploy(self,agent,action):
        effective = super().begin_deploy(agent,action)
        self.channel_history[agent.getFullName()] = selected_history(self.fallback_pending[agent.getFullName()])
        return effective

    def parent_observation(self,agent,parent,answer):
        if not parent.isAlive(): return answer
        started = time.perf_counter()
        name,asset = agent.getFullName(),parent.getFullName()
        assert agent.use_parent_last_action and agent.last_action_dim == 9 and agent.parent_dim == 30
        assert len(agent.parents) == 1 
        now = float(agent.manager.getElapsedTime())
        history = copy.deepcopy(self.channel_history.get(name))
        if history: assert 0 < now-history['time'] <= 3.
        def guard():
            info = agent.actionInfos[asset]
            return dict(buffer=agent.last_action_obs[asset],launchFlag=info.launchFlag,
                        target=plain(info.target.to_json()),
                        shot_times=sorted((str(k),float(agent.manager.getTime()-v)) for k,v in info.lastShotTimes.items()))
        before_state, before_rng = fingerprint(guard()),self.rng_digest()
        original = answer.copy()
        returned,changed = feedback(answer,history,self.channel_mode == 'TF2F')
        assert answer.tobytes() == original.tobytes(), 'observation hook wrote into original returned buffer'
        assert fingerprint(guard()) == before_state and self.rng_digest() == before_rng, 'NN hook changed shot state or RNG'
        self.channel_pending[(now,name)] = dict(time=now,agent=name,asset=asset,mode=self.channel_mode,
            history=history,changed=changed,actual_parent=encode_array(original),nn_parent=encode_array(returned),
            physical_state_before_sha256=before_state,physical_state_after_sha256=before_state,
            rng_before_sha256=before_rng,rng_after_sha256=before_rng)
        elapsed = time.perf_counter()-started
        assert elapsed <= .25, 'NN observation hook budget exceeded'
        self.channel_step_seconds += elapsed
        return returned

    def flush(self,action_time,actions):
        for name in self.pending:
            row = self.channel_pending[(action_time,name)]
            assert row['time'] == action_time
            row['nn_action'] = copy.deepcopy(self.pending[name]['original_action'])
            self.channel_stream.write(row)
            if row['changed']:
                self.channel_changes += 1
                if self.channel_first_change is None: self.channel_first_change = action_time
        super().flush(action_time,actions)
        self.channel_seconds.append(self.channel_step_seconds)
        self.channel_step_seconds = 0.
        # env.step may have already constructed next-frame observations.
        # Preserve those; discard observations never consumed by a policy action.
        self.channel_pending = {k:v for k,v in self.channel_pending.items() if k[0] > action_time}

    def close(self,completed):
        super().close(completed)
        save(self.dest/'channel_manifest.json',dict(schema=1,completed=completed,mode=self.channel_mode,
            stream=self.channel_stream.close(),changed_observations=self.channel_changes,
            first_change_s=self.channel_first_change,step_compute_seconds=self.channel_seconds,
            only_returned_parent_shot_features=True,agent_buffer_shot_times_and_physical_fire_unchanged=True,
            feedback_semantics='baseline-gated no-shot only after TF2 fallback; accepted physical fire is retained'))


def install(runtime):
    counts = original_install(runtime)
    module = importlib.import_module('SubmissionAgent.R8ContestPyAgentSample01')
    cls = module.R8ContestPyAgentSample01
    original = cls.makeParentStateObservation
    def observed(agent,parent,fObs,fMotion):
        return runtime.parent_observation(agent,parent,original(agent,parent,fObs,fMotion))
    cls.makeParentStateObservation = observed
    return dict(original_taps=counts,channel_mode=runtime.channel_mode,physical_deploy_unmodified=True,
                only_returned_parent_features_3_to_8=True)
