import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments/2026-10-27_o1-generator-rest"))
import launch
import controller


class RestControllerTests(unittest.TestCase):
    def test_three_planned_pairs_are_normal_reservations_all_old_retries_count(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            mib = 1024**2
            kinds = ("H4_Blue", "B26_Red", "B26_Blue")
            spec = dict(jobs=[dict(id=k) for k in kinds], source_publisher_all_raw_cap_bytes=16*mib,
                native_pair_all_raw_cap_bytes=48*mib, prior_retry_pool_bytes_consumed=0,
                cpu_all_retry_raw_pool_bytes=128*mib,
                budget=dict(total_reserved_bytes=9714641674,new_bytes_reserved=6473482738))
            (root/"campaign.json").write_text(json.dumps(spec))

            def add(kind, n):
                p=root/"runs"/(kind+str(n))/"job01"
                p.mkdir(parents=True)
                (p/"execution.json").write_text(json.dumps(dict(kind=kind)))

            for kind in ("sources",)+kinds:
                add(kind,1)
            with patch.object(launch,"HERE",root), patch.object(launch,"ROOT",root), \
                    patch.object(launch,"FIRST_CAMPAIGN",root/"previous"):
                self.assertEqual(launch.reservation()["retries_reserved_bytes"],0)
                add("H4_Blue",2);add("H4_Blue",3);add("sources",2);add("sources",3)
                self.assertEqual(launch.reservation()["retries_reserved_bytes"],128*mib)
                self.assertTrue(launch.reservation()["fits"])
                add("B26_Red",2)
                self.assertFalse(launch.reservation()["fits"])

    def test_completed_h4_red_cannot_be_prepared_again(self):
        with patch.object(launch,"frozen",return_value=dict(jobs=[dict(id="H4_Blue"),dict(id="B26_Red"),dict(id="B26_Blue")])), \
                patch.object(launch,"token") as credential:
            with self.assertRaises(AssertionError):
                launch.prepare("H4_Red")
            credential.assert_not_called()

    def test_unknown_post_acceptance_keeps_monitor(self):
        with tempfile.TemporaryDirectory() as directory:
            attempt=Path(directory);(attempt/"job01").mkdir()

            def failed(path):
                (path/"job01/post_once.lock").write_text("once")
                raise OSError("connection lost after POST")

            with patch.object(launch,"prepare",return_value=attempt),patch.object(launch,"push",side_effect=failed), \
                    patch.object(controller,"start_watch") as watch:
                with self.assertRaises(OSError):controller.dispatch("B26_Red")
                watch.assert_called_once_with(attempt)


if __name__ == "__main__":
    unittest.main()
