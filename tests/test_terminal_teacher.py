"""O1の介入点だけを既回収native票とstdlibで検査。ML/Ray起動なし。"""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.terminal_teacher import connect, validate_probe
from src.official_terminal_score import score_terminal


class TeacherTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths = list((ROOT / "experiments/2026-10-27_o1-generator-native/runs/002_pair/job01/recovered/files").rglob("terminal_score_probe.json"))
        if not paths:
            raise AssertionError("検査済みnative計測票が必要")
        cls.record = json.loads(paths[0].read_bytes())

    def episode(self, r):
        return dict(outcome=copy.deepcopy(r["legacy_outcome"]), score=copy.deepcopy(r["legacy_manager_score"]),
                    moment=[object()], reward_total={"x": 9.0}, match_maker_result={"winner": "Blue"})

    def test_only_outcome_replaced(self):
        record = copy.deepcopy(self.record)
        episode = self.episode(record)
        before = copy.deepcopy(record)
        control, _ = connect(episode, record, "Ctrain")
        self.assertIs(control, episode)
        candidate, receipt = connect(episode, record, "O1")
        self.assertEqual(candidate["outcome"], record["candidate_utility_by_player"])
        self.assertIsNot(candidate["outcome"], episode["outcome"])
        for key in episode.keys() - {"outcome"}:
            self.assertIs(candidate[key], episode[key])
        self.assertEqual(record, before)
        self.assertEqual(episode["outcome"], record["legacy_outcome"])
        self.assertEqual(receipt["changed_fields"], ["outcome"])

    def test_real_probe_values_differ_from_binary(self):
        utilities = validate_probe(self.record)
        self.assertNotEqual(utilities, self.record["legacy_outcome"])

    def test_reject_missing_failed_tampered(self):
        for field, value in (("status", "failed"), ("teacher_values_unchanged", False),
                             ("launched_missiles", {"Red": 0, "Blue": 0}),
                             ("candidate_utility_by_player", {}), ("raw_winner", "unknown")):
            with self.subTest(field=field):
                r = copy.deepcopy(self.record)
                r[field] = value
                with self.assertRaises((ValueError, KeyError)):
                    connect(self.episode(r), r, "O1")

    def test_reject_episode_disagreement(self):
        ep = self.episode(self.record)
        ep["outcome"][next(iter(ep["outcome"]))] = 0
        with self.assertRaises(ValueError): connect(ep, self.record, "O1")
        with self.assertRaises(ValueError): connect(None, self.record, "O1")
        with self.assertRaises(ValueError): connect(self.episode(self.record), self.record, "other")

    def test_official_multihit_is_unclipped_but_o1_teacher_bound_is_preserved(self):
        r=copy.deepcopy(self.record);winner='Red';r['raw_winner']=winner
        r['remaining_missiles']=dict(r['initial_missiles'])
        for v in r['final_fighters'].values():v['remaining_missiles']=v['initial_missiles']
        red=next(v for v in r['final_fighters'].values() if v['team']=='Red' and v['initial_missiles']>0)
        red['remaining_missiles']-=1;r['remaining_missiles']['Red']-=1
        r['launched_missiles']=dict(Red=1,Blue=0);r['hit_counts']=dict(Red=3,Blue=0)
        r['official']=score_terminal(winner=winner,end_reason='ELIMINATION',spent_time=600.,hit_counts=r['hit_counts'],launched_missiles=r['launched_missiles'],error=False)
        r['legacy_outcome']={p:1 if t==winner else -1 for p,t in r['player_teams'].items()}
        r['candidate_utility_by_player']={p:r['official']['utilities'][t] for p,t in r['player_teams'].items()}
        ep=self.episode(r);self.assertTrue(any(abs(v)>1 for v in validate_probe(r).values()))
        original,_=connect(ep,r,'Ctrain');self.assertIs(original,ep)
        with self.assertRaisesRegex(ValueError,'範囲内教師値'):connect(ep,r,'O1')

    def test_explicit_terminal_branches(self):
        for reason in ("ELIMINATION", "TIMEUP", "PENALTY"):
            for winner in ("Red", "Blue", ""):
                r = copy.deepcopy(self.record)
                r["raw_winner"] = winner
                r["official"] = score_terminal(winner=winner or "Draw", end_reason=reason, spent_time=1200,
                    hit_counts=r["hit_counts"], launched_missiles=r["launched_missiles"], error=False)
                r["legacy_outcome"] = {p: 0 if not winner else 1 if t == winner else -1 for p, t in r["player_teams"].items()}
                r["candidate_utility_by_player"] = {p: r["official"]["utilities"][t] for p, t in r["player_teams"].items()}
                result, _ = connect(self.episode(r), r, "O1")
                self.assertEqual(result["outcome"], r["candidate_utility_by_player"])
                if reason == "TIMEUP": self.assertTrue(all(v == 0 for v in result["outcome"].values()))


if __name__ == "__main__": unittest.main()
