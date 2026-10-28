"""得点計測の旧ラベル維持/例外/複数reset/保存経路を検査。native/ML起動なし。"""
import copy
import json
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from terminal_probe_fixture import Fighter, Generator, StubEnvironment
from src.terminal_score_probe import execute_with_probe, probed_environment_class, write_episode_probe

Measured = probed_environment_class(StubEnvironment, fighter_type=Fighter, weapon_from_json=lambda x: x)


class ProbeTests(unittest.TestCase):
    def test_original_episode_nn_calls_hidden_actions_rng_and_physics_unchanged(self):
        original = StubEnvironment.outcome
        random.seed(17)
        normal = Generator(StubEnvironment({}))
        episode = normal.execute()
        rng = random.getstate()
        random.seed(17)
        measured = Generator(Measured(dict(terminal_score_probe=True)))
        with tempfile.TemporaryDirectory() as directory:
            result = execute_with_probe(measured, probe_path=Path(directory) / "probe.json")
            record = json.loads((Path(directory) / "probe.json").read_text())
        self.assertIs(result, measured.episode)
        self.assertEqual(result, episode)
        self.assertEqual(measured.calls, normal.calls)
        self.assertEqual(measured.calls, 16)
        self.assertEqual(measured.common, normal.common)
        self.assertEqual(measured.env.physics, normal.env.physics)
        self.assertEqual(measured.env.env.manager.events, normal.env.env.manager.events)
        self.assertEqual(random.getstate(), rng)
        self.assertIs(StubEnvironment.outcome, original)
        self.assertEqual(record["hit_counts"], dict(Red=1, Blue=0))
        self.assertEqual(record["launched_missiles"], dict(Red=1, Blue=1))
        self.assertEqual(len(record["initial_fighters"]), 10)
        self.assertEqual(record["legacy_outcome"]["0"], 1)
        self.assertAlmostEqual(record["candidate_utility_by_player"]["0"], 1.0)

    def test_three_resets_clear_previous_handlers_and_counts(self):
        env = Measured(dict(terminal_score_probe=True))
        with tempfile.TemporaryDirectory() as directory:
            for i in range(3):
                execute_with_probe(Generator(env), probe_path=Path(directory) / f"{i}.json")
                self.assertEqual(env._terminal_score_probe.hits, dict(Red=1, Blue=0))
                self.assertEqual(len(env.env.manager.callbacks["Hit"]), 1)

    def test_incomplete_unsaved_and_error_episodes_never_finish_or_reset(self):
        with self.assertRaises(ValueError):
            Measured({})
        env = Measured(dict(terminal_score_probe=True))
        with self.assertRaises(ValueError):
            env.terminal_score_record()
        env.reset()
        env.outcome(); env.score()
        with self.assertRaises(ValueError):
            env.terminal_score_record()
        with self.assertRaises(ValueError):
            env.reset()
        env.fail = True
        with self.assertRaisesRegex(RuntimeError, "original step failure"):
            env.step({})
        self.assertTrue(env._terminal_score_probe.failed)

    def test_missing_dead_fighter_or_invalid_event_is_rejected(self):
        env = Measured(dict(terminal_score_probe=True))
        generator = Generator(env)
        generator.execute()
        env.env.manager.assets.pop(1)
        with self.assertRaises(ValueError):
            env.terminal_score_record()
        env = Measured(dict(terminal_score_probe=True))
        env.reset()
        with self.assertRaises(KeyError):
            env._terminal_score_probe.on_hit({})
        self.assertTrue(env._terminal_score_probe.failed)

    def test_failure_keeps_raw_counters_and_original_exception(self):
        generator = Generator(Measured(dict(terminal_score_probe=True)))
        episode = generator.execute()
        before = copy.deepcopy(episode)
        generator.env._terminal_score_probe.hits['Red'] = 3
        original = ValueError('synthetic scorer failure')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'terminal_score_probe.json'
            with patch('src.terminal_score_probe.score_terminal', side_effect=original):
                with self.assertRaises(ValueError) as caught:
                    write_episode_probe(path, generator.env, episode)
            self.assertIs(caught.exception, original)
            failure = Path(directory) / 'failure.json'
            record = json.loads(failure.read_bytes())
            self.assertEqual(record['hit_counts'],dict(Red=3,Blue=0))
            self.assertEqual(record['initial_missiles']['Red']-record['remaining_missiles']['Red'],1)
            self.assertFalse(record['official_score_validated'])
            self.assertFalse(path.exists())
            raw = failure.read_bytes()
            with self.assertRaises(ValueError):write_episode_probe(path,generator.env,episode)
            self.assertEqual(failure.read_bytes(),raw)
        self.assertEqual(episode,before)

    def test_sidecar_is_exclusive_and_episode_is_unmodified(self):
        generator = Generator(Measured(dict(terminal_score_probe=True)))
        episode = generator.execute()
        expected = copy.deepcopy(episode)
        generator.env.terminal_score_record()
        with self.assertRaises(ValueError):
            generator.env.reset()  # 計算済みでも保存前は再利用しない。
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "probe.json"
            write_episode_probe(path, generator.env, episode)
            with self.assertRaises(FileExistsError):
                write_episode_probe(path, generator.env, episode)
        self.assertEqual(episode, expected)


if __name__ == "__main__":
    unittest.main()
