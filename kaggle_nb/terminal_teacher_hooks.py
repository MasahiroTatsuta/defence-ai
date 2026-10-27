"""新しいO1 workerでだけ有効にする学習接続。旧ソース・旧原票は変更しない。"""
import os
from pathlib import Path


def install():
    from handyrl.generation import Generator
    from src.terminal_score_probe import write_episode_probe
    from src.terminal_teacher import connect
    from io_utils import arm_dir, save
    if getattr(Generator, "_terminal_teacher_installed", False):
        return
    original = Generator.execute

    def execute(self, models, args):
        # pool_hooksが中央seed・元Generator・全moment監査を先に一度だけ実行する。
        episode = original(self, models, args)
        folder = arm_dir() / "episodes" / f"{args['match_info']['pool']['index']:04d}"
        write_episode_probe(folder / "terminal_score_probe.json", self.env, episode)
        record = self.env.terminal_score_record()
        result, receipt = connect(episode, record, os.environ["POOL_TEACHER_ARM"])
        save(folder / "terminal_teacher.json", receipt)
        return result

    Generator.execute = execute
    Generator._terminal_teacher_installed = True


def replay_note(replay, episode, original):
    """最初の実batchを元episode/playerへ結び付ける。replayの選択や乱数は変更しない。"""
    from io_utils import arm_dir, read, append
    arm = os.environ["POOL_TEACHER_ARM"]
    index = episode["args"]["match_info"]["pool"]["index"]
    folder = arm_dir() / "episodes" / f"{index:04d}"
    receipt = read(folder / "terminal_teacher.json")
    # JSONではplayerの整数キーが文字列になる。値を変換せず対応だけを明示する。
    if receipt["arm"] != arm or {str(k): v for k, v in episode["outcome"].items()} != receipt["teacher_outcome"]:
        raise ValueError("replayに接続された教師値が計測票と不一致")
    selected = [p for p, policy in enumerate(episode["policy_map"]) if policy == "Learner"]
    if len(selected) != 1:
        raise ValueError("独立player replayの1機だけを受け取る")
    ordinal = getattr(replay, "pool_records", 0)
    original(replay, episode)
    if ordinal < 16:
        append(arm_dir() / "replay_teacher_rows.jsonl", dict(replay_ordinal=ordinal,
            generation_index=index, players=selected, arm=arm, teacher_outcome=receipt["teacher_outcome"],
            legacy_outcome=receipt["legacy_outcome"], official_utility=receipt["official_utility"]))
