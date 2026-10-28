"""学習Environmentへ明示的に接続する読取専用の終局得点計測。

既存のoutcome/score/reward/stepの返却値を置き換えず、追加forwardを行わない。
ASRC型は呼出元から渡す。ローカルではnativeをimportせずスタブ検査できる。
"""
import copy
import hashlib
import json
import math
from pathlib import Path

from src.official_terminal_score import TEAMS, launched_from_inventory, score_terminal

SCHEMA = "terminal-score-probe-v1"


def _inventory(manager, fighter_type):
    result = {}
    for ref in manager.getAssets():
        fighter = ref()
        if not isinstance(fighter, fighter_type):
            continue
        name, team = fighter.getFullName(), fighter.getTeam()
        if name in result or team not in TEAMS:
            raise ValueError("Fighterの名前/陣営が不正")
        counts = (fighter.numMsls, fighter.remMsls)
        if any(type(n) is not int or n < 0 for n in counts) or counts[1] > counts[0]:
            raise ValueError("Fighterの弾数が不正")
        result[name] = dict(team=team, initial_missiles=counts[0], remaining_missiles=counts[1])
    if any(sum(row["team"] == t for row in result.values()) != 5 for t in TEAMS):
        raise ValueError("4戦闘機＋護衛の全10Fighterを取得できない")
    return result


def _sum_inventory(inventory, field):
    return {t: sum(row[field] for row in inventory.values() if row["team"] == t) for t in TEAMS}


class TerminalScoreProbe:
    def __init__(self, manager, fighter_type, weapon_from_json):
        self.manager, self.fighter_type, self.weapon_from_json = manager, fighter_type, weapon_from_json
        self.initial = _inventory(manager, fighter_type)
        if any(row["initial_missiles"] != row["remaining_missiles"] for row in self.initial.values()):
            raise ValueError("reset直後に初期弾数と残弾が異なる")
        self.hits = dict.fromkeys(TEAMS, 0)
        self.failed = False
        self.record = None
        self.saved = False
        # 公式Fightと同じくreset後に登録する。v1.1.0のManager.resetは旧handlerをclearする。
        manager.getRuler()().manager.addEventHandler("Hit", self.on_hit)

    def on_hit(self, args):
        try:
            if self.failed or self.record is not None:
                raise ValueError("終了/失敗後のHitイベント")
            team = self.weapon_from_json(args["wpn"]).getTeam()
            if team not in TEAMS:
                raise ValueError("Hitの陣営が不明")
            self.hits[team] += 1
        except BaseException:
            self.failed = True
            raise

    def finish(self, environment, legacy_outcome, legacy_score):
        if self.failed or environment.terminal() is not True:
            raise ValueError("失敗/途中試合は得点計測を完了しない")
        if self.record is not None:
            return copy.deepcopy(self.record)
        final = _inventory(self.manager, self.fighter_type)
        if set(final) != set(self.initial) or any(
            final[n]["team"] != self.initial[n]["team"]
            or final[n]["initial_missiles"] != self.initial[n]["initial_missiles"] for n in final
        ):
            raise ValueError("終局Fighter集合/初期弾数が変化（死亡機を除外しない）")
        initial = _sum_inventory(self.initial, "initial_missiles")
        remaining = _sum_inventory(final, "remaining_missiles")
        launched = launched_from_inventory(initial, remaining)
        ruler = self.manager.getRuler()()
        raw_winner = ruler.winner
        winner = "Draw" if raw_winner in ("", "Draw") else raw_winner
        computed = score_terminal(winner=winner, end_reason=ruler.getEndReason(),
                                  spent_time=self.manager.getElapsedTime(), hit_counts=self.hits,
                                  launched_missiles=launched, error=False)
        players = environment.players()
        if set(players) != set(legacy_outcome) or set(players) != set(legacy_score):
            raise ValueError("旧outcome/scoreのplayer集合が不一致")
        teams = {p: environment.teams[p] for p in players}
        if any(t not in TEAMS for t in teams.values()):
            raise ValueError("player陣営が不明")
        for p in players:
            expected = 0 if raw_winner == "" else 1 if teams[p] == raw_winner else -1
            if type(legacy_outcome[p]) is not int or legacy_outcome[p] != expected:
                raise ValueError("元Environmentの勝敗教師値が変更されている")
            if type(legacy_score[p]) not in (int, float) or not math.isfinite(legacy_score[p]):
                raise ValueError("旧manager scoreが不正")
        self.record = dict(
            schema=SCHEMA, status="complete", mode="measure_only", teacher_values_unchanged=True,
            initial_fighters=self.initial, final_fighters=final, initial_missiles=initial,
            remaining_missiles=remaining, launched_missiles=launched, hit_counts=dict(self.hits),
            legacy_outcome=dict(legacy_outcome), legacy_manager_score=dict(legacy_score),
            player_teams=teams, raw_winner=raw_winner, official=computed,
            candidate_utility_by_player={p: computed["utilities"][teams[p]] for p in players},
        )
        return copy.deepcopy(self.record)


def probed_environment_class(base_class, *, fighter_type, weapon_from_json):
    """明示した新しいenvクラスだけを計測する。baseクラスのmonkeypatchはしない。"""
    class ProbedEnvironment(base_class):
        terminal_score_probe_mode = "measure_only"

        def __init__(self, args):
            if args.get("terminal_score_probe") is not True:
                raise ValueError("計測専用envにはterminal_score_probe=trueが必要")
            super().__init__(args)
            self._terminal_score_probe = None
            self._legacy_terminal_values = {}

        def reset(self, *args, **kwargs):
            if self._terminal_score_probe is not None and not self._terminal_score_probe.saved:
                raise ValueError("前episodeの計測未回収（失敗原本を保持して停止）")
            result = super().reset(*args, **kwargs)
            self._legacy_terminal_values = {}
            self._terminal_score_probe = TerminalScoreProbe(self.env.manager, fighter_type, weapon_from_json)
            return result

        def step(self, *args, **kwargs):
            if self._terminal_score_probe is None:
                raise ValueError("計測reset前のstep")
            try:
                return super().step(*args, **kwargs)
            except BaseException:
                self._terminal_score_probe.failed = True
                raise

        def outcome(self):
            result = super().outcome()
            self._legacy_terminal_values["outcome"] = copy.deepcopy(result)
            return result

        def score(self):
            result = super().score()
            self._legacy_terminal_values["score"] = copy.deepcopy(result)
            return result

        def terminal_score_record(self):
            if self._terminal_score_probe is None or set(self._legacy_terminal_values) != {"outcome", "score"}:
                raise ValueError("元Generatorがoutcome/scoreを読んだ後だけ計測票を取得する")
            return self._terminal_score_probe.finish(
                self, self._legacy_terminal_values["outcome"], self._legacy_terminal_values["score"])

    return ProbedEnvironment


def _save_probe_failure(path, environment, error):
    """例外時だけ生カウンタを保持。得点化/再試行せず、元例外を置換しない。"""
    probe = getattr(environment, "_terminal_score_probe", None)
    record = dict(schema="terminal-score-probe-failure-v1", status="failed",
                  error_type=type(error).__name__, error_message=str(error),
                  performance_samples_added=0, official_score_validated=False)
    if probe is not None:
        probe.failed = True
        record.update(hit_counts=copy.deepcopy(probe.hits), initial_fighters=copy.deepcopy(probe.initial),
                      legacy_terminal_values=copy.deepcopy(getattr(environment, "_legacy_terminal_values", {})))
        try:
            final = _inventory(probe.manager, probe.fighter_type)
            record.update(final_fighters=final, initial_missiles=_sum_inventory(probe.initial, "initial_missiles"),
                          remaining_missiles=_sum_inventory(final, "remaining_missiles"),
                          spent_time=probe.manager.getElapsedTime())
            ruler = probe.manager.getRuler()()
            record.update(raw_winner=ruler.winner, end_reason=ruler.getEndReason())
        except Exception as snapshot_error:
            record["snapshot_error"] = type(snapshot_error).__name__ + ": " + str(snapshot_error)
    failure = Path(path).parent / "failure.json"
    failure.parent.mkdir(parents=True, exist_ok=True)
    # 先行する故障原本がある場合は書き換えない。
    try:
        with failure.open("x") as stream:
            json.dump(record, stream, sort_keys=True, ensure_ascii=False, allow_nan=False)
            stream.write("\n")
    except FileExistsError:
        pass


def write_episode_probe(path, environment, episode):
    """元Generatorのepisodeは変更せず、完走後に別ファイルへ計測票を保存する。"""
    if episode is None:
        raise ValueError("欠損episodeは保存しない")
    try:
        record = environment.terminal_score_record()
    except BaseException as error:
        try:
            _save_probe_failure(path, environment, error)
        except Exception as save_error:
            import sys
            print("terminal score failure snapshot save failed:", type(save_error).__name__,
                  file=sys.stderr, flush=True)  # 元の計測例外は置き換えない。
        raise
    if record["legacy_outcome"] != episode["outcome"] or record["legacy_manager_score"] != episode["score"]:
        raise ValueError("Generatorの旧教師値と計測票が不一致")
    data = (json.dumps(record, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)
    environment._terminal_score_probe.saved = True
    return dict(file=path.name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def execute_with_probe(generator, *args, probe_path, **kwargs):
    """既存Generator.executeを1度だけ実行し、結果をそのまま返す接続口。"""
    episode = generator.execute(*args, **kwargs)
    write_episode_probe(probe_path, generator.env, episode)
    return episode
