"""通常/得点計測の対を、全streamと独立した物理/Hit原票から検査する。

API全回収側が固定したmanifest SHAを受け取る。stub合格をnative合格へ昇格しない。
"""
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys

from kaggle_nb.shared_source import verify_reference
from src.official_terminal_score import TEAMS, launched_from_inventory, score_terminal
from src.terminal_score_probe import SCHEMA as PROBE_SCHEMA

SCHEMA = "terminal-score-neutrality-v1"
MAX_STREAM_BYTES = 256 * 1024**2


def _json_native(value):
    """Generatorのnp.sum scalarも、元episodeを変更せずJSONへ保存する。numpyはimportしない。"""
    if isinstance(value, dict):
        return {k: _json_native(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_native(v) for v in value]
    if type(value) in (str, int, float, bool, type(None)):
        return value
    if type(value).__module__.split(".")[0] == "numpy" and getattr(value, "ndim", None) == 0:
        scalar = value.item()
        if type(scalar) in (int, float, bool):
            return scalar
    raise TypeError("証拠票にはJSON値またはnumpy scalarだけを保存する")


def write_case_manifest(path, *, environment, episode, binding, resources, initial_rng, final_rng,
                        allow_stub=False):
    """既存workerが閉じたstreamを参照する証拠票を作る。新しいNN/物理計算は行わない。

    native区分は実行場所から決める。fixtureはallow_stub=Trueを明示し、nativeにならない。
    all-raw API回収後、ここで作ったmanifestのSHAを外側で固定してcheck_pairへ渡す。
    """
    path = Path(path)
    native = sys.platform == "linux" and Path("/kaggle/input").is_dir() and sys.version_info[:2] == (3, 10)
    if not native and not allow_stub:
        raise ValueError("native証拠票の作成はKaggle Python3.10専用")
    if environment.terminal() is not True or episode is None:
        raise ValueError("途中/欠損episodeの証拠票は作らない")
    measured = getattr(environment, "terminal_score_probe_mode", None) == "measure_only"
    names = ["source_reference.json", "common.jsonl.gz", "trace.jsonl.gz", "truth_events.jsonl.gz"]
    if measured:
        if not environment._terminal_score_probe.saved or environment._terminal_score_probe.failed:
            raise ValueError("計測票が未保存または失敗")
        names.append("terminal_score_probe.json")
    elif (path.parent / "terminal_score_probe.json").exists():
        raise ValueError("通常群へ計測票が混入")
    files = {}
    for name in names:
        source = path.parent / name
        data = source.read_bytes()
        files[name] = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    ruler = environment.env.manager.getRuler()()
    manifest = dict(schema=SCHEMA, mode="measured" if measured else "normal", completed=True, error=None,
                    binding=binding, kaggle_native=native, resources=resources,
                    legacy_outcome=episode["outcome"], legacy_manager_score=episode["score"],
                    reward_total=episode["reward_total"], raw_winner=ruler.winner, end_reason=ruler.getEndReason(),
                    initial_rng=initial_rng, final_rng=final_rng, files=files)
    data = (json.dumps(_json_native(manifest), sort_keys=True, allow_nan=False) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(data)
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def _digest(value):
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError("SHA256の形式が不正")


def _file(root, name, pin):
    path = (root / name).resolve()
    path.relative_to(root.resolve())
    if path.stat().st_size != pin["bytes"]:
        raise ValueError("evidence容量不一致")
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024**2), b""):
            h.update(block)
    if h.hexdigest() != pin["sha256"]:
        raise ValueError("evidence SHA不一致")
    return path


def _stream(path, category):
    h, count, total = hashlib.sha256(), 0, 0
    kinds, hits, shots = Counter(), dict.fromkeys(TEAMS, 0), dict.fromkeys(TEAMS, 0)
    first = last = None
    with gzip.open(path, "rb") as stream:
        while True:
            line = stream.readline(4 * 1024**2 + 1)
            if not line:
                break
            total += len(line)
            if len(line) > 4 * 1024**2 or total > MAX_STREAM_BYTES or not line.endswith(b"\n"):
                raise ValueError("stream容量超過または行欠損")
            row = json.loads(line)
            h.update(line)
            count += 1
            first, last = row if first is None else first, row
            kinds[row["kind"]] += 1
            if (category == "common" and row["kind"] == "policy" and not row["done"]
                    and row["policy_kind"] == "L50"):
                kinds["nn_forward"] += 1
                for key in ("action_sha256", "hidden_before", "hidden_after", "rng_before", "rng_after", "observation_sha256"):
                    _digest(row[key])
                f = row["forward"]
                if f["valid"] is not True or f["hidden_elements"] != 512:
                    raise ValueError("NN/hiddenの完了証拠不足")
                counts = f["counts"]
                if (set(counts) != {"finite", "nan", "negative_inf", "positive_inf"}
                        or any(type(v) is not int or v < 0 for v in counts.values())
                        or sum(counts.values()) != 37 or counts["nan"] or counts["positive_inf"]):
                    raise ValueError("NN出力のNaN/件数が不正")
                for key in ("inputs", "output", "rng_before", "rng_after"):
                    _digest(f[key])
            if category == "events":
                if row["kind"] not in ("Shot", "Hit") or row["team"] not in TEAMS:
                    raise ValueError("未対応truth event")
                (hits if row["kind"] == "Hit" else shots)[row["team"]] += 1
    if category == "common" and (kinds["reset_rng"] != 1 or any(
        not kinds[k] for k in ("observation", "policy_reward", "nn_forward", "control")
    )):
        raise ValueError("NN/行動/報酬/RNGのstreamが欠損")
    if category == "physics" and (count < 2 or first["kind"] != "reset" or not kinds["step"]):
        raise ValueError("初期/進行物理streamが欠損")
    return dict(sha256=h.hexdigest(), rows=count, bytes=total, first=first, last=last,
                hit_counts=hits, shot_counts=shots)


def check_pair(normal_manifest, measured_manifest, *, binding, manifest_sha256, source_bundle,
               native_required=True):
    needed = {"seed", "color", "opponent", "agent_zip_sha256", "environment_source_sha256",
              "protocol_sha256", "source_bundle_sha256"}
    if (not needed <= set(binding) or type(binding["seed"]) is not int or not 0 <= binding["seed"] < 2**31
            or binding["color"] not in TEAMS or not isinstance(binding["opponent"], str) or not binding["opponent"]):
        raise ValueError("seed/陣営/相手/重み・ソースの固定bindingが不完全")
    for key in ("agent_zip_sha256", "environment_source_sha256", "protocol_sha256", "source_bundle_sha256"):
        _digest(binding[key])
    manifests, streams, roots = [], [], []
    for mode, supplied in (("normal", normal_manifest), ("measured", measured_manifest)):
        path = Path(supplied)
        raw = path.read_bytes()
        if len(raw) > 1024**2 or hashlib.sha256(raw).hexdigest() != manifest_sha256[mode]:
            raise ValueError("全回収側のmanifest SHA不一致")
        m = json.loads(raw)
        if (m["schema"] != SCHEMA or m["mode"] != mode or m["completed"] is not True
                or m["error"] is not None or m["binding"] != binding):
            raise ValueError("対の条件/完了状態が不正")
        if type(m["kaggle_native"]) is not bool or (native_required and not m["kaggle_native"]):
            raise ValueError("stubをnative検査へ昇格しない")
        r = m["resources"]
        if (r["python_version"][:2] != [3, 10] or r["internet_enabled"] is not False
                or r["model_warmup"] is not False or not 1 <= len(r["cpu_affinity"]) <= 4
                or len(set(r["cpu_affinity"])) != len(r["cpu_affinity"])
                or any(type(cpu) is not int or cpu < 0 for cpu in r["cpu_affinity"])):
            raise ValueError("CPU4/offline/Python3.10/warmup条件が不正")
        for key, limit in (("max_action_seconds", 3.0), ("factory_plus_first_seconds", 3.0),
                           ("peak_rss_bytes", 7.5 * 1024**3)):
            v = r[key]
            if type(v) not in (int, float) or not math.isfinite(v) or not 0 < v < limit:
                raise ValueError("公式/初回時間・メモリ制限超過または欠損")
        root = path.parent
        roots.append(root)
        files = m["files"]
        required = {"source_reference.json", "common.jsonl.gz", "trace.jsonl.gz", "truth_events.jsonl.gz"}
        if not required <= set(files) or (mode == "measured" and "terminal_score_probe.json" not in files):
            raise ValueError("必須原本が欠損")
        checked = {name: _file(root, name, pin) for name, pin in files.items()}
        source = verify_reference(checked["source_reference.json"], source_bundle)
        if source["reference"]["archive"]["sha256"] != binding["source_bundle_sha256"]:
            raise ValueError("共通Inputが異なる")
        streams.append({key: _stream(checked[name], key) for key, name in (
            ("common", "common.jsonl.gz"), ("physics", "trace.jsonl.gz"), ("events", "truth_events.jsonl.gz")
        )})
        manifests.append(m)
    a, b = manifests
    if a["kaggle_native"] != b["kaggle_native"]:
        raise ValueError("stub/nativeを混在させない")
    for key in ("cpu_identity", "cpu_affinity", "python_version", "python_executable", "worker_session"):
        if a["resources"][key] != b["resources"][key]:
            raise ValueError("同CPU/同セッションの対でない")
    for key in ("legacy_outcome", "legacy_manager_score", "reward_total", "raw_winner", "end_reason", "initial_rng", "final_rng"):
        if a[key] != b[key]:
            raise ValueError("元教師値/報酬/終局/RNGが変化: " + key)
    for key in ("initial_rng", "final_rng"):
        _digest(a[key])
    for category in ("common", "physics", "events"):
        for key in ("sha256", "rows", "bytes"):
            if streams[0][category][key] != streams[1][category][key]:
                raise ValueError("通常/計測stream不一致: " + category)
    probe = json.loads((roots[1] / "terminal_score_probe.json").read_bytes())
    if (probe["schema"] != PROBE_SCHEMA or probe["status"] != "complete" or probe["mode"] != "measure_only"
            or probe["teacher_values_unchanged"] is not True):
        raise ValueError("計測票が不正")
    if (probe["legacy_outcome"] != b["legacy_outcome"] or probe["legacy_manager_score"] != b["legacy_manager_score"]
            or probe["raw_winner"] != b["raw_winner"] or probe["official"]["end_reason"] != b["end_reason"]):
        raise ValueError("計測票と元episodeが不一致")
    physics = streams[1]["physics"]
    for state, field, missiles in ((physics["first"]["state"], "initial_fighters", "initial_missiles"),
                                   (physics["last"]["state"], "final_fighters", "remaining_missiles")):
        fighters = state["fighters"]
        if set(fighters) != set(probe[field]) or len(fighters) != 10:
            raise ValueError("物理原票と全Fighter集合が不一致")
        for name, fighter in fighters.items():
            if (fighter["team"] != probe[field][name]["team"]
                    or fighter["remaining_missiles"] != probe[field][name][missiles]):
                raise ValueError("物理原票と弾数計測が不一致")
    initial = {t: sum(v["initial_missiles"] for v in probe["initial_fighters"].values() if v["team"] == t) for t in TEAMS}
    remaining = {t: sum(v["remaining_missiles"] for v in probe["final_fighters"].values() if v["team"] == t) for t in TEAMS}
    launched = launched_from_inventory(initial, remaining)
    events = streams[1]["events"]
    if (initial != probe["initial_missiles"] or remaining != probe["remaining_missiles"]
            or launched != probe["launched_missiles"] or launched != events["shot_counts"]
            or probe["hit_counts"] != events["hit_counts"]):
        raise ValueError("独立した物理/Shot/Hit計数と計測票が不一致")
    winner = "Draw" if b["raw_winner"] in ("", "Draw") else b["raw_winner"]
    expected = score_terminal(winner=winner, end_reason=b["end_reason"],
                              spent_time=physics["last"]["state"]["time"],
                              hit_counts=events["hit_counts"], launched_missiles=launched, error=False)
    if expected != probe["official"] or probe["candidate_utility_by_player"] != {
        p: expected["utilities"][t] for p, t in probe["player_teams"].items()
    }:
        raise ValueError("物理/イベント原票からの公式得点再計算が不一致")
    return dict(status="passed_native" if a["kaggle_native"] else "passed_stub_only",
                binding=binding, zero_tolerance_streams=True, unchanged_teacher_values=True,
                official_score_recomputed_from_independent_trace=True, performance_samples_added=0,
                cpp_rng_internal_state_captured=False)


def check_recovered_pair(recovered, *, inventory_sha256, expected_metadata, expected_cell_sha256,
                         normal_manifest_name, measured_manifest_name, binding, source_bundle,
                         native_required=True):
    """fetch後の全原本・保存版・4セル・Input参照を結び付けて対を検査する。

    inventory SHA/metadata/セルSHAは外側の固定計画・API回収時に確定した値を渡す。
    差し替えたInputや旧保存版を推測採用しない。この関数自身はAPIを呼ばない。
    """
    root = Path(recovered).resolve()
    data = (root / "inventory.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != inventory_sha256:
        raise ValueError("API全回収inventory SHA不一致")
    inventory = json.loads(data)
    actual = {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file() and p != root / "inventory.json"}
    if actual != set(inventory):
        raise ValueError("API全原本に欠損または余分なファイル")
    for name, pin in inventory.items():
        _file(root, name, pin)
    required = {"notebook.ipynb", "metadata.json", "status.json", "output-list.json", "kernel-log.json",
                normal_manifest_name, measured_manifest_name}
    if not required <= set(inventory):
        raise ValueError("保存版API原本または対のmanifestが欠損")
    status = json.loads((root / "status.json").read_bytes())
    if status["status"] != "complete" or status["hasFailureMessage"] is not False or status["failureMessage"]:
        raise ValueError("Kaggle保存版が正常終端していない")
    metadata = json.loads((root / "metadata.json").read_bytes())
    needed = {"ref", "currentVersionNumber", "isPrivate", "enableGpu", "enableInternet", "dockerImage",
              "machineShape", "kernelDataSources", "datasetDataSources"}
    if not needed <= set(expected_metadata) or any(metadata[k] != v for k, v in expected_metadata.items()):
        raise ValueError("保存版/実行環境/InputのAPI metadataが不一致")
    if metadata["isPrivate"] is not True or metadata["enableGpu"] is not False or metadata["enableInternet"] is not False:
        raise ValueError("CPU/private/offlineの保存版ではない")
    notebook = json.loads((root / "notebook.ipynb").read_bytes())
    if len(notebook["cells"]) != 4 or len(expected_cell_sha256) != 4:
        raise ValueError("保存4セルが不完全")
    for cell, digest in zip(notebook["cells"], expected_cell_sha256):
        source = cell["source"]
        source = "".join(source) if isinstance(source, list) else source
        if cell["cell_type"] != "code" or hashlib.sha256(source.encode()).hexdigest() != digest:
            raise ValueError("保存版の実セルソースが不一致")
    pins = {k: inventory[name]["sha256"] for k, name in (
        ("normal", normal_manifest_name), ("measured", measured_manifest_name))}
    pair = check_pair(root / normal_manifest_name, root / measured_manifest_name, binding=binding,
                      manifest_sha256=pins, source_bundle=source_bundle, native_required=native_required)
    return dict(status=pair["status"], all_recovered_files_sha_verified=len(inventory),
                saved_metadata_and_four_cells_match=True, pair=pair, performance_samples_added=0)
