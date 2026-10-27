import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "experiments/2026-10-27_o1-generator-native"
sys.path.insert(0, str(HERE))
import controller
import launch


class ControllerTests(unittest.TestCase):
    def test_unknown_post_acceptance_still_starts_monitor(self):
        with tempfile.TemporaryDirectory() as directory:
            attempt = Path(directory)
            (attempt / "job01").mkdir()

            def failed_push(path):
                (path / "job01/post_once.lock").write_text("once")
                raise OSError("transport interruption after POST")

            with patch.object(launch, "prepare", return_value=attempt), \
                    patch.object(launch, "push", side_effect=failed_push), \
                    patch.object(controller, "start_watch") as watch:
                with self.assertRaises(OSError):
                    controller.dispatch("pair")
                watch.assert_called_once_with(attempt)

    def test_preflight_refusal_cannot_post(self):
        with patch.object(launch, "prepare", side_effect=BlockingIOError("occupied")), \
                patch.object(launch, "push") as push, patch.object(controller, "start_watch") as watch:
            with self.assertRaises(BlockingIOError):
                controller.dispatch("pair")
            push.assert_not_called()
            watch.assert_not_called()

    def test_all_old_versions_count_against_retry_pool(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            mib = 1024**2
            (root / "campaign.json").write_text(json.dumps(dict(
                source_publisher_all_raw_cap_bytes=16*mib, native_pair_all_raw_cap_bytes=48*mib,
                cpu_all_retry_raw_pool_bytes=128*mib,
                budget=dict(total_reserved_bytes=9714641674, new_bytes_reserved=6473482738))))
            for kind in ("sources", "pair"):
                for i in range(3):
                    path = root / "runs" / (kind + str(i)) / "job01"
                    path.mkdir(parents=True)
                    (path / "execution.json").write_text(json.dumps(dict(kind=kind)))
            with patch.object(launch, "HERE", root), patch.object(launch, "ROOT", root):
                good = launch.reservation()
                self.assertEqual(good["retries_reserved_bytes"], 128*mib)
                self.assertTrue(good["fits"])
                path = root / "runs/pair4/job01"
                path.mkdir(parents=True)
                (path / "execution.json").write_text(json.dumps(dict(kind="pair")))
                bad = launch.reservation()
                self.assertEqual(bad["retries_reserved_bytes"], 176*mib)
                self.assertFalse(bad["fits"])


if __name__ == "__main__":
    unittest.main()
