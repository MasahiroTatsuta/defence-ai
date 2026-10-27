import copy
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from terminal_probe_fixture import FROZEN, Fighter, Generator, StubEnvironment
from kaggle_nb.shared_source import build_bundle, install_bundle
from kaggle_nb.score_probe_connection import ENV_MODULE, MeasuredGenerator, prepare_overlay
from src.terminal_score_probe import probed_environment_class


class ConnectionTests(unittest.TestCase):
    def test_overlay_checks_old_source_and_changes_only_explicit_environment_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = {"project/" + name: ROOT / name for name in (
                "src/official_terminal_score.py", "src/terminal_score_probe.py", "kaggle_nb/score_probe_connection.py")}
            sources["project/overlays/ASRCAISim1ScoreProbe.py"] = ROOT / (
                "simulator/sample/scripts/R8Contest/HandyRLSample/handyrl/envs/ASRC/ASRCAISim1ScoreProbe.py")
            ref = build_bundle(sources, root / "input.zip")
            install_bundle(root / "input.zip", ref, root / "input_code", root / "ref.json")
            original = root / "repo/handyrl/envs/ASRC/ASRCAISim1.py"
            original.parent.mkdir(parents=True)
            original.write_bytes(FROZEN.read_bytes())
            pin = hashlib.sha256(original.read_bytes()).hexdigest()
            args = dict(env="ASRCAISim1", teams=["Red", "Blue"], env_config={"keep": [1, 2]})
            before = copy.deepcopy(args)
            result = prepare_overlay(root / "repo", root / "input_code", ref,
                                     baseline_environment_sha256=pin, env_args=args)
            self.assertEqual(args, before)
            self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(), pin)
            self.assertEqual(result["env_args"], {**before, "env": ENV_MODULE, "terminal_score_probe": True})
            self.assertFalse(result["teacher_changed"])
            self.assertTrue(original.with_name("ASRCAISim1ScoreProbe.py").is_file())
            with self.assertRaises(FileExistsError):
                prepare_overlay(root / "repo", root / "input_code", ref,
                                baseline_environment_sha256=pin, env_args=args)
            with self.assertRaises(ValueError):
                prepare_overlay(root / "repo", root / "input_code", ref,
                                baseline_environment_sha256="0" * 64, env_args=args)

    def test_generator_wrapper_returns_original_episode_and_persists_before_next_reset(self):
        cls = probed_environment_class(StubEnvironment, fighter_type=Fighter, weapon_from_json=lambda x: x)
        generator = Generator(cls(dict(terminal_score_probe=True)))
        original_execute = Generator.execute
        with tempfile.TemporaryDirectory() as directory:
            wrapped = MeasuredGenerator(generator, directory)
            for index in range(2):
                result = wrapped.execute()
                self.assertIs(result, generator.episode)
                self.assertTrue((Path(directory) / f"{index:06d}" / "terminal_score_probe.json").is_file())
            self.assertEqual(wrapped.completed_episodes, 2)
            self.assertIs(wrapped.env, generator.env)
        self.assertIs(Generator.execute, original_execute)
        with self.assertRaises(ValueError):
            MeasuredGenerator(Generator(StubEnvironment({})), "unused")


if __name__ == "__main__":
    unittest.main()
