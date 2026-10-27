"""実Generatorと凍結adapterの関数を偽依存で検査。ローカルでTorch/Ray/nativeは起動しない。"""
import ast
import copy
import importlib.util
from pathlib import Path
import random
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from test_generator_score_recorder import Env, Model, Stream, digest, generator_class
from terminal_probe_fixture import Fighter
from kaggle_nb.generator_score_rest_recorder import RestGenerationRecorder
from kaggle_nb.generator_score_rest_runner import fresh_episode_class
from src.terminal_score_probe import probed_environment_class, execute_with_probe

HELPERS = ROOT / ("experiments/2026-10-20_reward-r1-main-retry2/job01/recovered/files/"
                  "reward_r1_main_retry2_20261020T035154Z/helpers")
sys.path.insert(0, str(HELPERS))
import training_adapter as adapter
from frozen_policy import FrozenL50Policy


class FrozenEnv(Env):
    def reset(self, *args, **kwargs):
        result = super().reset(*args, **kwargs)
        self.player_list = [(f"Actor{p}", 0) for p in range(8)]
        self.policy_map = ["Learner"]*4 + ["FrozenL50"]*4
        self.dones = dict.fromkeys(range(8), False)
        if getattr(self,"missing_initial_reward",False):
            del self.rewards
        elif getattr(self,"initial_fixed_reward",0):
            self.rewards={p:self.initial_fixed_reward for p in self.players()}
        return result

    def observation_space(self, player):
        return {}

    def action_space(self, player):
        return {}

    def step(self, actions):
        result = super().step(actions)
        self.rewards = {p:.1 for p in self.players()}
        return result


def run(record, measured=False, missing_initial_reward=False, compatibility=True, initial_reward=0):
    cls = probed_environment_class(FrozenEnv, fighter_type=Fighter, weapon_from_json=lambda x:x) if measured else FrozenEnv
    env = cls(dict(terminal_score_probe=measured))
    env.missing_initial_reward=missing_initial_reward
    env.initial_fixed_reward=initial_reward
    instances = []

    class Policy:
        def __init__(self, args):
            self.model, self.hidden, self.resets = None, {}, 0
            self.received_rewards=[]
            instances.append(self)

        def reset(self):
            self.hidden = {}
            self.resets += 1

        def step(self, observation, reward, done, info, name, obs_space, ac_space):
            self.received_rewards.append(reward)
            if self.model is None:
                self.model = Model()
            hidden = self.hidden.get(name, self.model.init_hidden())
            outputs = self.model.inference(observation, hidden)
            self.hidden[name] = outputs["hidden"]
            return self.model.get_action_dist(outputs["policy"], None).sample(False, None)

    module = SimpleNamespace(CpuPolicy=Policy, getUserPolicy=lambda args:Policy(args))

    class Hooks:
        def __init__(self, recorded, common, decisions):
            self.common, self.observed_times = common, {}

        def install_policy(self, module, kind):
            original = module.CpuPolicy.step
            hooks = self

            def step(policy, observation, reward, done, info, name, obs_space, ac_space):
                before = digest(policy.hidden.get(name))
                answer = original(policy, observation, reward, done, info, name, obs_space, ac_space)
                hooks.common.write(dict(kind="policy", policy_kind="L50", done=False, agent=name,
                    time=hooks.observed_times[name], hidden_before=before, hidden_after=digest(policy.hidden[name]),
                    forward=dict(valid=True, hidden_elements=512)))
                return answer

            module.CpuPolicy.step = step

    stream, recorder = Stream(), None
    factory = module.getUserPolicy
    model = Model()
    marker = SimpleNamespace(inference=lambda *a: (_ for _ in ()).throw(AssertionError("outer frozen inference")))
    if record:
        recorder = RestGenerationRecorder(env, opponent="B26", stream=stream,
            truth=SimpleNamespace(reset=lambda *a:None, step=lambda *a:None), typed=digest,
            rng=lambda:digest(random.getstate()), summarize=lambda r:dict(valid=True,
                hidden_elements=512, counts=dict(finite=37,nan=0,negative_inf=0,positive_inf=0)),
            progress=lambda *a:None).attach()
        factory = recorder.frozen_factory(module, hooks_class=Hooks, check_loaded_state=lambda m:None)
        wrapped = recorder.model(model, "Learner", factory_seconds=.01)
    else:
        wrapped = model
    gen_cls = generator_class()
    namespace = dict(gen_cls.generate.__globals__, _pool_factory=lambda env,args,train,models:
                     adapter.FrozenEpisode(env,args,train,models,dict(package="B26",members={"fake":"bound"})))
    source = (HELPERS.parent / "repo/handyrl/generation.py").read_text()
    exec(compile(adapter.patched_tree(source), "actual-frozen-generator-adapter", "exec"), namespace)
    gen_cls.generate = namespace["generate"]
    monitor = SimpleNamespace(onEpisodeBegin=lambda:None, onEpisodeEnd=lambda x:{})
    train = dict(custom_classes={"Monitor":lambda e:monitor}, match_monitor_class="Monitor", observation=False,
        policy_to_train="Learner", gamma=.997, compress_steps=16, record_hidden_in=False,
        replay_buffer_config=dict(discard_untrainable_players=True,independent_replay_for_each_player=True))
    gen = gen_cls(env,train)
    args = dict(match_info={},match_type="g",deterministics=dict(Learner=False,FrozenL50=False),
                exploration=dict(Learner=.4,FrozenL50=None))
    fake_torch = SimpleNamespace(cuda=SimpleNamespace(is_available=lambda:False), get_num_threads=lambda:1)
    random.seed(91)
    fixed_cls=fresh_episode_class(adapter.FrozenEpisode) if compatibility else adapter.FrozenEpisode
    with patch.dict(sys.modules, torch=fake_torch), patch.object(adapter,"FrozenEpisode",fixed_cls), patch.object(adapter,"make_frozen",
            side_effect=lambda package,members,allowed_names:FrozenL50Policy(factory,allowed_names=allowed_names)):
        with tempfile.TemporaryDirectory() as directory:
            result = execute_with_probe(gen,dict(Learner=wrapped,FrozenL50=marker),args,
                probe_path=Path(directory)/"probe.json") if measured else gen.execute(dict(Learner=wrapped,FrozenL50=marker),args)
    stats = recorder.finish() if recorder else None
    return result, stream.rows, stats, model, instances, digest(random.getstate())


class RestRecorderTests(unittest.TestCase):
    def test_missing_first_reward_reproduces_native_failure_and_zero_default_preserves_episode(self):
        with self.assertRaises(AttributeError):
            run(False,missing_initial_reward=True,compatibility=False)
        baseline=run(False)
        normal=run(True,missing_initial_reward=True)
        measured=run(True,True,missing_initial_reward=True)
        self.assertEqual(baseline[0],normal[0])
        self.assertEqual(normal[0],measured[0])
        self.assertEqual(normal[1],measured[1])
        self.assertEqual(baseline[-1],normal[-1])
        self.assertEqual(normal[-1],measured[-1])
        self.assertEqual(normal[4][0].received_rewards,[0.0]*4+[.1]*4)

    def test_existing_initial_and_step_rewards_are_not_zeroed(self):
        result=run(True,initial_reward=7.)
        self.assertEqual(result[4][0].received_rewards,[7.]*4+[.1]*4)

    def test_h4_path_preserves_first_stage_recorder_stream_and_episode(self):
        import test_generator_score_recorder as first
        from functools import partial
        baseline = first.execute("normal")
        with patch.object(first, "GenerationRecorder", partial(RestGenerationRecorder, opponent="H4")):
            normal, measured = first.execute("normal"), first.execute("measured")
        self.assertEqual(baseline[0], normal[0])
        self.assertEqual(normal[0], measured[0])
        self.assertEqual(baseline[2], normal[2])
        self.assertEqual(normal[2], measured[2])
        self.assertEqual(normal[-1], measured[-1])

    def test_actual_frozen_branch_preserves_episode_and_rng_and_has_one_policy_no_outer_nn(self):
        bare, normal, measured = run(False), run(True), run(True, True)
        self.assertEqual(bare[0], normal[0])
        self.assertEqual(normal[0], measured[0])
        self.assertEqual(normal[1], measured[1])
        self.assertEqual(bare[-1], normal[-1])
        self.assertEqual(normal[-1], measured[-1])
        for value in (bare,normal,measured):
            self.assertEqual(len(value[4]), 1)
            policy = value[4][0]
            self.assertEqual((policy.resets,policy.model.calls,policy.model.samples),(1,8,8))
            self.assertEqual((value[3].calls,value[3].samples),(8,8))
            self.assertEqual(value[0]["frozen_l50_adapter"]["outer_model_inferences"],0)
            self.assertEqual(value[0]["frozen_l50_adapter"]["submitted_policy_calls"],8)
        self.assertEqual(normal[2]["frozen_forward_calls"],8)
        self.assertEqual(normal[2]["inference_calls"],dict(Learner=8,FrozenL50=8))

    def test_reject_unknown_opponent(self):
        with self.assertRaises(ValueError):
            RestGenerationRecorder(None,opponent="unknown",stream=None,truth=None,typed=None,rng=None,summarize=None,progress=None)


if __name__ == "__main__":
    unittest.main()
