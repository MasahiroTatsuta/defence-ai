"""凍結した実Generatorの関数全体をstdlibの偽依存で実行する。native保証には使わない。"""
import ast
import bz2
import collections
import copy
import hashlib
from pathlib import Path
import pickle
import random
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from terminal_probe_fixture import StubEnvironment, Fighter, FROZEN
from kaggle_nb.generator_score_recorder import GenerationRecorder
from src.terminal_score_probe import probed_environment_class, execute_with_probe


def digest(value):
    return hashlib.sha256(repr(value).encode()).hexdigest()


class Stream:
    def __init__(self):
        self.rows = []

    def write(self, value):
        self.rows.append(copy.deepcopy(value))


class Env(StubEnvironment):
    def __init__(self, args):
        super().__init__(args)
        self.policy_map = ["Learner"] * 4 + ["H4"] * 4
        self.env.matchInfo = {}

    def setMatch(self, info):
        self.env.matchInfo = info

    def turns(self):
        return self.players()

    def observers(self):
        return []

    def observation(self, player):
        return dict(player=player, time=self.env.manager.elapsed)

    def legal_actions(self, player):
        return {"turn": [0, 1]}

    def getImitationInfo(self):
        return {}

    def getAuxiliaryTaskTruth(self):
        return {}


class Model:
    def __init__(self):
        self.calls = self.samples = 0

    def init_hidden(self):
        return [0.] * 512

    def inference(self, obs, hidden):
        self.calls += 1
        self.result = dict(policy=[0.] * 37, hidden=[x + 1 for x in hidden], value=.2)
        return self.result

    def get_action_dist(self, *args):
        model = self

        class Distribution:
            def sample(self, *args):
                model.samples += 1
                return dict(turn=random.random())

            def log_prob(self, action):
                return {"turn": 0.}

        return Distribution()


def generator_class():
    path = FROZEN.parents[2] / "generation.py"
    tree = ast.parse(path.read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Generator")
    ns = dict(random=random, collections=collections, bz2=bz2, cloudpickle=pickle,
              ray=SimpleNamespace(put=lambda x: x), np=SimpleNamespace(sum=sum))
    exec(compile(ast.Module(body=[cls], type_ignores=[]), str(path) + "#stub-dependencies", "exec"), ns)
    return ns["Generator"]


def execute(mode, record=True, fail=False):
    cls = Env if mode == "normal" else probed_environment_class(Env, fighter_type=Fighter, weapon_from_json=lambda x: x)
    env = cls(dict(terminal_score_probe=mode == "measured"))
    env.fail = fail
    models = {p: Model() for p in ("Learner", "H4")}
    actual = dict(models)
    stream = Stream()
    if record:
        truth = SimpleNamespace(reset=lambda *a: None, step=lambda *a: None)
        recorder = GenerationRecorder(env, stream=stream, truth=truth, typed=digest,
            rng=lambda: digest(random.getstate()), progress=lambda *a: None,
            summarize=lambda result: dict(valid=True, hidden_elements=len(result["hidden"]),
                counts=dict(finite=37, nan=0, negative_inf=0, positive_inf=0))).attach()
        actual = {p: recorder.model(m, p, factory_seconds=.01) for p, m in models.items()}
    monitor = SimpleNamespace(onEpisodeBegin=lambda: None, onEpisodeEnd=lambda x: {})
    train = dict(custom_classes={"Monitor": lambda e: monitor}, match_monitor_class="Monitor",
                 observation=False, policy_to_train="Learner", gamma=.997, compress_steps=16,
                 record_hidden_in=False, replay_buffer_config=dict(discard_untrainable_players=True))
    gen = generator_class()(env, train)
    args = dict(match_info={}, match_type="g", deterministics=dict(Learner=False, H4=False),
                exploration=dict(Learner=.4, H4=None))
    random.seed(71)
    with tempfile.TemporaryDirectory() as directory:
        result = (gen.execute(actual, args) if mode == "normal" else execute_with_probe(
            gen, actual, args, probe_path=Path(directory) / "probe.json"))
    if record:
        recorder.finish()
    return result, models, stream.rows, digest(random.getstate())


class RecorderTests(unittest.TestCase):
    def test_real_generator_method_is_unchanged_by_recording_or_probe_and_has_no_extra_calls(self):
        bare = execute("normal", False)
        normal = execute("normal")
        measured = execute("measured")
        self.assertEqual(bare[0], normal[0])
        self.assertEqual(normal[0], measured[0])
        self.assertEqual(normal[2], measured[2])
        self.assertEqual(bare[3], normal[3])
        self.assertEqual(normal[3], measured[3])
        for result in (bare, normal, measured):
            for model in result[1].values():
                self.assertEqual((model.calls, model.samples), (8, 8))
        moments = pickle.loads(bz2.decompress(normal[0]["moment"][0]))
        self.assertTrue(all(v is None for m in moments for v in m["hidden_in"].values()))
        nn = [row for row in normal[2] if row["kind"] == "policy" and row["policy_kind"] == "L50"]
        self.assertEqual(len(nn), 8)
        self.assertTrue(all(r["hidden_before"] != r["hidden_after"] for r in nn))

    def test_original_step_failure_propagates(self):
        with self.assertRaisesRegex(RuntimeError, "original step failure"):
            execute("measured", fail=True)

    def test_inference_without_observation_is_rejected_before_forward(self):
        model = Model()
        recorder = GenerationRecorder(Env({}), stream=Stream(), truth=None, typed=digest,
            rng=lambda: digest(random.getstate()), summarize=lambda x: {}, progress=lambda *a: None)
        wrapped = recorder.model(model, "Learner", factory_seconds=0.)
        with self.assertRaises(ValueError):
            wrapped.inference({}, [0.])
        self.assertEqual(model.calls, 0)


if __name__ == "__main__":
    unittest.main()
