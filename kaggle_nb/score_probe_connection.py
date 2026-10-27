"""検証済み一時repoでだけ、旧Environment/Generatorへ得点計測を接続する。"""
import copy
import hashlib
from pathlib import Path

from src.terminal_score_probe import write_episode_probe

ENV_MODULE = "handyrl.envs.ASRC.ASRCAISim1ScoreProbe"


def prepare_overlay(repo, source_root, reference, *, baseline_environment_sha256, env_args):
    """Input全検査後の/tmp repo向け。旧env本体は変更せず新envモジュールを置く。

    source_rootはinstall_bundleの展開先。呼出側は返るpythonpath_prefixをworkerへ渡し、
    env_argsで新しいenvを明示選択する。旧pool seed hookは元クラスに引き続き作用する。
    """
    repo, source_root = Path(repo).resolve(), Path(source_root).resolve()
    if repo == Path("/kaggle/working") or Path("/kaggle/working") in repo.parents:
        raise ValueError("Outputへrepo全体を複製しない")
    if env_args["env"] not in ("ASRCAISim1", "handyrl.envs.ASRC.ASRCAISim1"):
        raise ValueError("未対応の旧env設定")
    original = repo / "handyrl/envs/ASRC/ASRCAISim1.py"
    if hashlib.sha256(original.read_bytes()).hexdigest() != baseline_environment_sha256:
        raise ValueError("旧envのSHAが不一致")
    required = (
        "project/src/official_terminal_score.py", "project/src/terminal_score_probe.py",
        "project/kaggle_nb/score_probe_connection.py", "project/overlays/ASRCAISim1ScoreProbe.py",
    )
    for name in required:
        data = (source_root / name).read_bytes()
        actual = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        if actual != reference["files"][name]:
            raise ValueError("Input計測ソースのSHA/bytes不一致")
    destination = original.with_name("ASRCAISim1ScoreProbe.py")
    with destination.open("xb") as stream:
        stream.write((source_root / required[-1]).read_bytes())
    args = copy.deepcopy(env_args)
    args.update(env=ENV_MODULE, terminal_score_probe=True)
    return dict(env_args=args, pythonpath_prefix=str(source_root / "project"),
                original_environment_sha256=baseline_environment_sha256,
                overlay_sha256=hashlib.sha256(destination.read_bytes()).hexdigest(), teacher_changed=False)


class MeasuredGenerator:
    """選択したworkerのGeneratorだけを包む。executeの結果/元クラスを変更しない。"""
    def __init__(self, generator, output_directory):
        if getattr(generator.env, "terminal_score_probe_mode", None) != "measure_only":
            raise ValueError("計測env以外のGeneratorには接続しない")
        self.original = generator
        self.output_directory = Path(output_directory)
        self.completed_episodes = 0

    def __getattr__(self, name):
        return getattr(self.original, name)

    def execute(self, *args, **kwargs):
        episode = self.original.execute(*args, **kwargs)
        path = self.output_directory / f"{self.completed_episodes:06d}" / "terminal_score_probe.json"
        write_episode_probe(path, self.original.env, episode)
        self.completed_episodes += 1
        return episode
