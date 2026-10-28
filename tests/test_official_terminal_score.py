"""配布Fightの得点分岐との照合。実ASRC/Ray/torchをimportせず実行する。"""
import ast
import copy
import itertools
import json
import math
from pathlib import Path
import random
import sys
import tempfile
import unittest
import hashlib
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.official_terminal_score import launched_from_inventory, score_terminal
from kaggle_nb.replay_terminal_scores import audit_campaign, replay_validation_result


class OfficialTerminalScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ZipFile(ROOT / "zip_data/simulator_dist_v1.1.0.zip") as archive:
            tree = ast.parse(archive.read("src/fight.py"))
        fight = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Fight")
        run = next(n for n in fight.body if isinstance(n, ast.FunctionDef) and n.name == "run")
        blocks = [n for n in run.body if isinstance(n, ast.If) and ast.dump(n.test) == ast.dump(
            ast.UnaryOp(op=ast.Not(), operand=ast.Name(id="error", ctx=ast.Load()))) ]
        if len(blocks) != 1:
            raise AssertionError("配布物の得点分岐を一意に取り出せない")
        cls.reference = compile(ast.Module(body=blocks, type_ignores=[]), "distribution-score-block", "exec")

    @staticmethod
    def inputs(**overrides):
        result = dict(winner="Red", end_reason="ELIMINATION", spent_time=600.0,
                      hit_counts={"Red": 1, "Blue": 0}, launched_missiles={"Red": 4, "Blue": 2}, error=False)
        result.update(overrides)
        return result

    def test_matches_unmodified_distribution_scoring_branch(self):
        counters = [(0, 0), (0, 3), (1, 1), (2, 8), (8, 8), (3, 20)]
        seconds = [0, 300, 600, 899.999, 900, 900.001, 1350, 1799.999, 1800, 1800.001, 2100]
        cases = itertools.product(("ELIMINATION", "PENALTY", "TIMEUP"),
                                  ("Red", "Blue", "Draw"), seconds, counters, counters)
        checked = 0
        for reason, winner, spent, red, blue in cases:
            with self.subTest(reason=reason, winner=winner, spent=spent, red=red, blue=blue):
                hits = dict(Red=red[0], Blue=blue[0])
                shots = dict(Red=red[1], Blue=blue[1])
                ns = dict(teams=["Blue", "Red"], episodeScores=dict(Red=0., Blue=0.), error=False,
                          endReason=reason, winner=winner, loser="Blue" if winner == "Red" else "Red",
                          hitCounts=hits, launchedMissiles=shots, spentTime=spent)
                exec(self.reference, ns)
                actual = score_terminal(winner=winner, end_reason=reason, spent_time=spent,
                                        hit_counts=hits, launched_missiles=shots, error=False)
                self.assertEqual(actual["scores"], ns["episodeScores"])
                for team in ("Red", "Blue"):
                    self.assertTrue(-1 <= actual["utilities"][team] <= 1)
                self.assertAlmostEqual(sum(actual["utilities"].values()), 0, places=15)
                checked += 1
        self.assertEqual(checked, 3564)

    def test_multiple_hit_events_match_official_without_clipping(self):
        # Official branch, including a losing team's rate>1, winner's S>1,
        # zero-shot denominator, and TIMEUP. No inference about this failed run's raw counters.
        for reason,winner,hits,shots in [
            ('ELIMINATION','Red',dict(Red=1,Blue=3),dict(Red=4,Blue=1)),
            ('PENALTY','Red',dict(Red=3,Blue=0),dict(Red=1,Blue=2)),
            ('ELIMINATION','Blue',dict(Red=0,Blue=2),dict(Red=0,Blue=0)),
            ('TIMEUP','Red',dict(Red=3,Blue=3),dict(Red=1,Blue=1)),
        ]:
            ns=dict(teams=['Blue','Red'],episodeScores=dict(Red=0.,Blue=0.),error=False,
                endReason=reason,winner=winner,loser='Blue' if winner=='Red' else 'Red',
                hitCounts=hits,launchedMissiles=shots,spentTime=600.)
            exec(self.reference,ns)
            result=score_terminal(winner=winner,end_reason=reason,spent_time=600.,hit_counts=hits,launched_missiles=shots,error=False)
            self.assertEqual(result['scores'],ns['episodeScores'])
        result=score_terminal(**self.inputs(hit_counts=dict(Red=3,Blue=0),launched_missiles=dict(Red=1,Blue=2)))
        self.assertGreater(result['scores']['Red'],1.)
        self.assertGreater(result['utilities']['Red'],1.)

    def test_zero_shots_draw_penalty_and_time_boundaries(self):
        self.assertAlmostEqual(score_terminal(**self.inputs(
            hit_counts=dict(Red=0, Blue=0), launched_missiles=dict(Red=0, Blue=0)))["scores"]["Red"], .7)
        self.assertEqual(score_terminal(**self.inputs(winner="Draw", end_reason="PENALTY"))["utilities"],
                         dict(Red=0., Blue=0.))
        self.assertEqual(score_terminal(**self.inputs(end_reason="TIMEUP"))["scores"], dict(Red=.5, Blue=.5))
        for seconds, bonus in [(0, .1), (900, .1), (1350, .05), (1800, 0), (2100, 0)]:
            self.assertEqual(score_terminal(**self.inputs(spent_time=seconds))["time_bonus"], bonus)
        self.assertEqual(score_terminal(**self.inputs(spent_time=300))["scores"],
                         score_terminal(**self.inputs(spent_time=600))["scores"])

    def test_inventory_counts_do_not_discard_remaining_missiles(self):
        # 入力は生存戦闘機・死亡戦闘機・護衛の順。護衛を除くと誤る例。
        initial = dict(Red=sum([8, 8, 4]), Blue=sum([8, 8, 4]))
        remaining = dict(Red=sum([6, 7, 3]), Blue=sum([8, 5, 4]))
        self.assertEqual(launched_from_inventory(initial, remaining), dict(Red=4, Blue=3))
        with self.assertRaises(ValueError):
            launched_from_inventory(dict(Red=1, Blue=0), dict(Red=2, Blue=0))

    def test_invalid_or_missing_inputs_are_not_successful_targets(self):
        bad = [dict(error=True), dict(error=None), dict(error=0), dict(winner="nocontest"),
               dict(winner=None), dict(end_reason="NOTYET"), dict(end_reason="UNKNOWN"),
               dict(spent_time=-1), dict(spent_time=math.nan), dict(spent_time=math.inf),
               dict(spent_time=True), dict(spent_time="600"), dict(hit_counts={"Red": 1}),
               dict(hit_counts=dict(Red=True, Blue=0)), dict(hit_counts=dict(Red=1.0, Blue=0)),
               dict(hit_counts=dict(Red=-1, Blue=0)),
               dict(launched_missiles=dict(Red=4, Blue=-1)),
               dict(launched_missiles=dict(Red=4, Blue=2, Green=0))]
        for changes in bad:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                score_terminal(**self.inputs(**changes))
        missing = self.inputs()
        del missing["error"]
        with self.assertRaises(TypeError):
            score_terminal(**missing)

    def test_no_input_mutation_or_random_state_change(self):
        values = self.inputs()
        before = copy.deepcopy(values)
        rng = random.getstate()
        result = score_terminal(**values)
        self.assertEqual(values, before)
        self.assertEqual(random.getstate(), rng)
        json.dumps(result, allow_nan=False)

    @staticmethod
    def saved_result():
        return dict(status="success", own="Red", win=1, loss=0, draw=0, details={"0": dict(
            error=False, red_error_message="", blue_error_message="", endReason="ELIMINATION",
            finishedTime=7.0, step_count=2, scores=dict(Red=.775, Blue=1 - .775),
            diagnostics=dict(schema="v1.1.0-hit-events-v1", distribution_version="1.1.0",
                score_basis="hit_events/all_fighters_remaining_missiles", spent_time=600.0,
                hit_counts=dict(Red=1, Blue=0), launched_missiles=dict(Red=4, Blue=2),
                hit_rates=dict(Red=.25, Blue=0.), time_bonus=.1, winner_hit_rate=.25))})

    def test_raw_adapter_uses_sim_time_and_preserves_original(self):
        original = self.saved_result()
        before = copy.deepcopy(original)
        result = replay_validation_result(original)
        self.assertAlmostEqual(result["scores"]["Red"], .775, places=15)
        self.assertEqual(result["spent_time"], 600)
        self.assertEqual(original, before)
        # メッセージ等ではなくraw sim時間を変更すると時間点不一致で拒否する。
        original["details"]["0"]["diagnostics"]["spent_time"] = 1350
        with self.assertRaises(ValueError):
            replay_validation_result(original)

    def test_raw_adapter_rejects_error_missing_counts_and_forged_scores(self):
        for mutation in ("error", "message", "missing", "score", "basis", "duplicate", "flags", "rate"):
            original = self.saved_result()
            detail = original["details"]["0"]
            if mutation == "error":
                detail["error"] = True
            elif mutation == "message":
                detail["blue_error_message"] = "failed"
            elif mutation == "missing":
                del detail["diagnostics"]["hit_counts"]
            elif mutation == "score":
                detail["scores"]["Red"] += .01
            elif mutation == "basis":
                detail["diagnostics"]["score_basis"] = "kills/alive_fighters"
            elif mutation == "duplicate":
                original["details"]["1"] = copy.deepcopy(detail)
            elif mutation == "flags":
                original["loss"] = 1
            else:
                detail["diagnostics"]["hit_rates"]["Red"] = True
            with self.subTest(mutation=mutation), self.assertRaises((ValueError, KeyError)):
                replay_validation_result(original)


class ArchivedEvidenceIntegrityTests(unittest.TestCase):
    def make_archive(self, root, *, duplicate=False, failed=False):
        def write(relative, data):
            raw = (json.dumps(data, allow_nan=False) + "\n").encode()
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())

        raw_name = "files/synthetic/run/card/0/validation_results.json"
        recovered = "campaign/runs/one/job01/recovered/"
        proof = write(recovered + raw_name, OfficialTerminalScoreTests.saved_result())
        inventory = write(recovered + "inventory.json", {raw_name: proof})
        receipt = write("campaign/runs/one/job01/recovery_report.json", dict(
            status="api_and_all_files_verified", job_id="one", verified_matches=1,
            archive_inventory_sha256=inventory["sha256"]))
        rows = write("campaign/verified_rows_all.json", [dict(
            card_id="card", job_id="one", verified=not failed, error=None, color="Red",
            score=.775, stage="resource", variant="F", seed=1, opponent="fixture")])
        canonical = dict(job_id="one", attempt="runs/one", report_sha256=receipt["sha256"], verified_matches=1)
        completion = write("campaign/completion.json", dict(
            canonical_match_errors=0, running_or_recovery_pending=0, rows_sha256=rows["sha256"],
            canonical=[canonical, canonical] if duplicate else [canonical]))
        binding = dict(path="campaign", matches=1, completion_sha256=completion["sha256"])
        return binding, root / (recovered + raw_name)

    def test_hash_chain_and_canonical_card_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binding, raw = self.make_archive(root)
            manifest = {}
            checked = audit_campaign(root, binding, manifest)
            self.assertEqual(checked["matches"], 1)
            self.assertEqual(len(manifest), 5)
            # SHA検査がなければ再計算を通る空白だけの変更も拒否する。
            raw.write_bytes(raw.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "SHA/bytes"):
                audit_campaign(root, binding, {})

    def test_duplicate_and_failed_cards_are_rejected_with_valid_hashes(self):
        for changes in [dict(duplicate=True), dict(failed=True)]:
            with self.subTest(changes=changes), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                binding, _ = self.make_archive(root, **changes)
                with self.assertRaises(ValueError):
                    audit_campaign(root, binding, {})


if __name__ == "__main__":
    unittest.main()
