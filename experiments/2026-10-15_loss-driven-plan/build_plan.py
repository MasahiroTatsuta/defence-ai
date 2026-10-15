"""敗戦型を分けた事前計画とカードを生成。実験・方策は実行しない。"""
import hashlib
import json
import math
import subprocess
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "8934e74"


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def seeds_in(value):
    result = set()
    if isinstance(value, dict):
        for key, item in value.items():
            if "seed" in key.lower():
                if type(item) is int and 26_000_000 <= item < 27_000_000:
                    result.add(item)
                if isinstance(item, list):
                    result.update(x for x in item if type(x) is int and 26_000_000 <= x < 27_000_000)
            result.update(seeds_in(item))
    elif isinstance(value, list):
        for item in value:
            result.update(seeds_in(item))
    return result


def main():
    sources = [
        "docs/RULES.md",
        "experiments/2026-10-15_public-loss-diagnostics/verification.json",
        "experiments/2026-10-15_public-loss-diagnostics/independent_audit.json",
        "experiments/2026-10-15_public-batch-2100-recovery/verification.json",
        "experiments/2026-10-13_v110-baseline-recovery/verification.json",
        "experiments/2026-10-13_submission-improvement-plan/design.json",
        "experiments/2026-10-13_submission-improvement-plan/validation_plan.json",
        "experiments/2026-10-13_submission-improvement-plan/seed_ledger.json",
        "experiments/2026-09-15_h4-direct-route/result.md",
        "experiments/2026-09-16_h4-near-lane/result.md",
        "experiments/2026-09-16_h4-overnight/result.md",
        "experiments/2026-09-25_guard-comparison/result.md",
        "experiments/2026-09-26_evasion-confirmation/result.md",
        "experiments/2026-10-07_ep1-final-recovery/result.md",
        "experiments/2026-10-08_ep2-final-recovery/result.md",
        "experiments/2026-10-14_l50-final-zip-check-resume2/campaign.json",
        "experiments/2026-10-14_l50-final-zip-recovery/verification.json",
    ]
    campaign = read(ROOT / sources[-2])
    archives = {}
    for label, name, expected in [
        ("H4", "h4_20261013_candidate.zip", "7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5"),
        ("L50", "learner50_20261014_candidate.zip", "e5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994"),
    ]:
        path = ROOT / "submissions" / name
        assert sha(path) == expected
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None
            members = {member: hashlib.sha256(archive.read(member)).hexdigest() for member in archive.namelist()}
        archives[label] = dict(path=str(path.relative_to(ROOT)), sha256=expected, bytes=path.stat().st_size, members=members)
    save("source_manifest.json", dict(planning_base_commit=BASE, sources_sha256={p: sha(ROOT / p) for p in sources}, archives=archives,
        runtime_sha256=campaign["runtime_sha256"], runtime_rehashed_this_turn=False,
        fixed_weight_sha256=archives["L50"]["members"]["model.pth"], native_or_model_load=False))

    hypotheses = dict(
        status="rules_frozen_for_future_read_only_diagnosis_no_candidate_selected",
        LI1=dict(name="観測侵入機への1機迎撃", base="L50", priority=1,
            hypothesis="観測できた侵入機へ必要時だけ1機の旋回を向けると、護衛喪失を減らし平均スコアを改善する可能性がある",
            single_intervention="Agent.deployへ渡すコピーのaction[0]['turn']だけ。NNの返却値・他フィールドは維持",
            permitted_inputs="元AgentがmakeObsで取得済みの自軍共有位置/速度/生存/初期弾数と、lastTrackInfoの位置/速度/匿名ID。敵の実名・役割・真値・未検知敵を加えない",
            native_implementation="getUserAgentClassで返す派生AgentのmakeObsは元観測を無変更で返し、許可情報だけを時刻/陣営別の共有キャッシュへ保存。deployで担当を一度選出し、元deployへ適用行動を渡す。Policyとのプロセス間の隠れた共有変数に依存しない",
            fixed_parameters=dict(radius_m=60000, horizon_seconds=120, parameter_sweep=False,
                rationale="局所侵入を定義する未検証の実験値。最適距離/ミサイル安全距離/正確な軌道予測という意味はない"),
            trigger="同一CRS水平相対位置r=enemy-escort、相対速度u。||r+u*t||<=60000となる最初のtが0<=t<=120なら候補。既に円内ならt=0。a=u.u,b=2r.u,c=r.r-R^2、正の二次方程式根を使う。相対速度0/解なし/進入が時間窓外は無介入",
            ranking="進入時刻、進入時の相対距離、現在距離、元track indexの昇順。敵の役割を順位に使わない",
            aim_point="選択された観測敵の位置+速度*進入時刻。現在の護衛座標への単純帰投ではない",
            assignment="同時刻の全自軍makeObsが揃った後、機体名順先頭の生存自軍視点を基準に一度選出。目標点への水平直線ETA=距離/max(水平速さ,元minimumV)が最小の生存戦闘機。同値は自軍機体名順。1時刻の担当は1機以下。自軍護衛は共有情報の初期弾数0の一意な機体として識別",
            steering="元Agentと同じMotionState.dirPtoH(...,'FSD',False)で観測目標点の方位を変換し、実runtimeのラジアンturnTableから角誤差最小を選ぶ。同値は元NN turnを優先、残る同値はindex昇順。JSONの度数と混同しない",
            no_change="危険候補なし/担当外/自機MWSあり/護衛死亡/正当な航跡欠落/done。MWS時も他機への担当移譲はしない。元の場外・高度補正を順序ごと維持",
            state="cacheは時刻・陣営・manager epochで分離。reset/試合巻戻しで破棄。呼出順変更で選出が変わる、同時に複数機へ適用、CRS不一致、曖昧な護衛、非有限値は診断失敗として止める",
            preserve=["model.pth/NN shape/forward/sampling/hidden", "元のNN観測とaction mask", "pitch/accel/target/shotThreshold/shotInterval", "MWS回避とnative安全補正", "適用後のlast_action_obs/残弾/履歴の自然な更新"],
            support_gate="固定診断のH4相手で赤青各1件以上、真値を事後照合した自軍護衛向け敵弾の発射より前に、その射手が許可された航跡として見え、LI1 shadowが厳密に異なるturnを提案。実行時の規則にはこの事後真値を渡さない。性能の証拠ではない",
            primary="H4", secondary="BenchMark"),
        NR1=dict(name="全ゲート成立内でraw RNorm最小", base="L50", priority=2,
            exact_rule_source="experiments/2026-10-13_submission-improvement-plan/design.json",
            rule_change=False, support_gate="既存規則どおりBenchMarkの赤青各1件以上で厳密に小さい別の全ゲート成立候補がある",
            primary="BenchMark", secondary="H4", purpose="射撃品質の別仮説。Publicの護衛敗戦を解消する証明ではない"),
        H4=dict(name="条件付き経由点完了のshadow", status="parked_after_public_shadow_support_only_in_existing_win",
            rule="外周1/4・警報なし・境界余裕>=元margin・未経由のとき、残弾ありかつ推定護衛航跡が存在しRNorm<=1なら経由点完了とみなす単一仮説",
            plan="今回の10明細で初回介入可能点だけを読取り。成績標本ではない。固定条件の新診断で目標推定/到達/損耗を分けるまで動作候補へ進めない"),
        training=dict(status="separate_future_design_not_scheduled", hypothesis="必要なら新版条件で観測・対戦分布を更新する学習。報酬・アーキテクチャ・相手分布を同時に変えない。NaN/環境/計算枠を別途確認"),
        branch_selection="Phase1の中立性と全原票が合格しLI1 supportを満たせばLI1だけ。LI1が未支持でNR1 supportが成立する場合だけNR1。両方未支持なら性能比較は開始しない。勝敗/平均スコアで枝を選ばない。探索不通過後に同じseedで別枝を試さない")
    save("hypotheses.json", hypotheses)

    neutrals = []
    for focal, opponent in (("L50", "BenchMark"), ("L50", "H4"), ("H4", "BenchMark")):
        for color in ("Red", "Blue"):
            neutrals.append(dict(id=f"{focal}_{opponent}_{color}", focal=focal, opponent=opponent, color=color, seed=26101501,
                instrument="H4とL50の存在する両側を同時に記録。H4/L50逆陣営を二重の対戦として増やさない"))
    anchors = read(ROOT / "experiments/2026-10-13_submission-improvement-plan/diagnostic_cases.json")["timeup_anchors"]
    known = [dict(id="known_TIMEUP_" + row["color"], focal="L50", opponent="BenchMark", color=row["color"], seed=row["seed"], raw_path=row["raw_path"], raw_sha256=row["raw_sha256"], diagnostic_selection="既存計画の陣営別最小TIMEUP seed") for row in anchors]
    base = ROOT / "experiments/2026-10-12_v110-baseline/job01/recovered"
    for color in ("Red", "Blue"):
        matches = sorted((base / "files").glob(f"*/matches/*_26101210_L50_H4_{color}/0/validation_results.json"))
        assert len(matches) == 1
        path = matches[0]
        raw = read(path)
        detail, = raw["details"].values()
        assert raw["loss"] == 1 and detail["endReason"] == "ELIMINATION" and detail["numAlives"][color] >= 3
        known.append(dict(id="known_escort_loss_" + color, focal="L50", opponent="H4", color=color, seed=26101210,
            raw_path=str(path.relative_to(ROOT)), raw_sha256=sha(path), diagnostic_selection="正式300戦でL50/H4・ELIMINATION敗北・自軍生存>=3の陣営別最小seed"))
    save("cases.json", dict(neutrality=neutrals, known_diagnostic_cases=known, known_outcomes_are_diagnostic_only=True,
        old_results_do_not_replace_new_same_cpu_reference=True, exact_old_outcome_replay_not_assumed=True))

    def pair_cards(cases, variants, phase):
        return [dict(phase=phase, pair_id=case["id"], variant=variant, seed=case["seed"], focal=case["focal"], opponent=case["opponent"], color=case["color"])
                for case in cases for variant in variants]

    def performance_cards(seeds, phase):
        cards = []
        for k, seed in enumerate(seeds):
            opponents = ("BenchMark", "H4") if k % 2 == 0 else ("H4", "BenchMark")
            variants = ("L50", "selected_candidate") if k % 2 == 0 else ("selected_candidate", "L50")
            for opponent in opponents:
                for color in (("Red", "Blue") if k % 2 == 0 else ("Blue", "Red")):
                    for variant in variants:
                        cards.append(dict(phase=phase, pair_id=f"{seed}_{opponent}_{color}", seed=seed, focal="L50", opponent=opponent, color=color, variant=variant))
        return cards

    exploration = list(range(26101510, 26101530))
    confirmation = list(range(26101610, 26101660))
    pilot_cases = [dict(id=f"pilot_{o}_{c}", focal="L50", opponent=o, color=c, seed=None) for o in ("BenchMark", "H4") for c in ("Red", "Blue")]
    final_cases = [dict(id=f"zip_{o}_{c}", focal="candidate_zip", opponent=o, color=c, seed=26101503) for o in ("BenchMark", "H4") for c in ("Red", "Blue")]
    schedule = dict(status="planned_not_implemented_or_started", selected_candidate=None,
        phase1_cold_prefix=pair_cards(neutrals, ("reference", "recorded"), "cold_prefix"),
        phase1_neutrality=pair_cards(neutrals, ("reference", "recorded"), "neutrality"),
        phase1_known_diagnosis=pair_cards(known, ("reference", "recorded"), "known_diagnosis"),
        phase2_pilot=pair_cards(pilot_cases, ("L50", "selected_candidate"), "pilot"),
        pilot_binding=dict(primary_cases="選択候補のsupportを満たした固定Phase1ケースから、各色で(seed,opponent,time,asset)最小を選ぶ。勝敗/スコアを使わない",
            secondary_cases_seed=26101502, required_matches=8,
            before_first_pilot_post="branch/source event SHA/candidate source SHA/具体8カードをbinding.jsonへ固定し検査。支持イベント以前は元L50と一致することを要求。8戦が全部無介入なら動作失敗で止め、別seedへ再抽選しない"),
        phase3_exploration=performance_cards(exploration, "exploration"),
        phase4_confirmation=performance_cards(confirmation, "confirmation"),
        phase5_final_zip=[dict(case, phase="final_zip", variant="candidate_zip") for case in final_cases],
        phase5_li1_selfplay=[dict(phase="final_zip_selfplay", pair_id="LI1_same_class_both_teams", focal="candidate_zip", opponent="candidate_zip", color="Red", seed=26101503, variant="candidate_zip_both_teams", conditional_on="LI1", purpose="同じAgent classの共有キャッシュが陣営間で混ざらないことを両側同時に検査。性能標本ではない")],
        exploration_seeds=exploration, confirmation_seeds=confirmation,
        limits=dict(cpu_vcpus=4, action_seconds=3.0, memory_gib=7.5, python="3.10", offline=True, private=True, warmup=False,
            max_parallel=2, notebook_hours=4, match_wall_seconds=1800, campaign_wall_hours=24, new_output_budget_gib=2, free_disk_reserve_gib=10),
        environment={key: campaign[key] for key in ("distribution_version", "docker_image", "runtime_sha256", "kernel_input", "kernel_input_version", "dataset_input", "dataset_input_version")},
        old_samples_or_public_records_added_to_performance=0, auto_adopt=False, new_jobs_started=0, new_posts=0)
    schedule["start_gates"] = dict(
        phase1="cold最初L50/BM Redの1対→原票回収合格→残cold10件→同条件full最初1対→残neutrality10戦→known8戦。全て前段原票合格後",
        phase2="全Phase1原票/中立性/許可情報とsupportが合格。選択枝と具体8カードのbinding、候補実装の軽量検査を先に固定",
        phase3="Phase2全8戦、支持イベントに対応したlive介入、最初介入前一致/境界/時間/RSS/全原票が合格",
        phase4="探索160戦全件の元L50との統計が事前条件を通過。同じ候補コードとパラメータだけ",
        phase5="追試400戦が独立に通過。実ZIPの4戦、LI1なら同じclassを両側に使う同型戦1件も検査。自動投稿なし")
    save("schedule.json", schedule)
    save("statistics_spec.json", dict(
        objective="元L50からの改善とL50選択枠の置換判断。H4置換/未知投稿者への優位はこの比較では判定しない",
        primary_by_candidate={"LI1": "H4", "NR1": "BenchMark"}, secondary_by_candidate={"LI1": "BenchMark", "NR1": "H4"},
        independent_units="同seedの赤青平均を先に作り、候補−元L50の対応差をseedごとに1個。探索n=20、追試n=50",
        formula="d_s=((C_R+C_B)-(A_R+A_B))/2; mean=sum(d_s)/n; SE=sqrt(sum((d_s-mean)^2)/(n*(n-1)))",
        pass_gate="全件原票/対照/環境/有限値/制限合格・エラー0、主mean>0かつSE>0かつmean>=2*SE、副mean>=0、相手別/陣営別の負2SEフラグなし",
        side_flags="各opponent/colorのseed単位対応差が負かつmean<=-2*SEなら悪化。SE=0かつ負も悪化。主SE=0は改善確定にしない",
        inference_limit="副平均非負/悪化フラグなしは非劣性の証明ではない。2SEは本プロジェクトの事前ゲートで、未知相手の性能保証ではない",
        confirmation="探索通過した同一ルール・同一パラメータだけを別50seed400戦で元L50と再比較。探索と合算しない。追試不通過は不採用。途中seed追加/早期成績停止/良い陣営だけ採用なし",
        diagnostic_metrics=["自軍護衛喪失時刻と最初の敵護衛向け実発射/命中", "敵護衛の正しい探知と誤推定", "自軍護衛を撃った機体の観測可否とNN選択/短絡ゲート", "射撃要求/実発射/命中/残弾", "LI1発動時の配置・担当一意性・警報優先", "H4の中央損耗/外周の目標推定・進出時刻"],
        diagnostic_metrics_do_not_replace_mean_score=True, no_candidate_selected=True))

    # 旧予約を保持し、現HEADの固定seedを持つ計画類も確認する。
    canonical = {"campaign.json", "design.json", "validation_plan.json", "manifest.json", "execution.json", "build_manifest.json", "comparison_spec.json", "seed_ledger.json", "seed_preflight.json", "plan.json"}
    names = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", BASE, "--", "experiments", "kaggle_nb"], cwd=ROOT, text=True).splitlines()
    prior, inventory = set(), {}
    for name in names:
        path = ROOT / name
        if path.name not in canonical or not path.is_file():
            continue
        found = seeds_in(read(path))
        if found:
            prior.update(found)
            inventory[name] = dict(sha256=sha(path), seeds=sorted(found))
    prior.update(range(26100630, 26100650))
    old = read(ROOT / "experiments/2026-10-13_submission-improvement-plan/seed_ledger.json")
    prior.update(old["new_reserved_seeds"])
    fresh = {26101501, 26101502, 26101503, *exploration, *confirmation}
    assert not prior & fresh, sorted(prior & fresh)
    save("seed_ledger.json", dict(status="new_reservations_disjoint_from_fixed_previous_plans", planning_base_commit=BASE,
        prior_seed_count=len(prior), prior_sources=inventory, preserved_prior_NR1_reservations=old["new_reserved_seeds"],
        new_reserved_seeds=sorted(fresh), new_seed_count=len(fresh), overlap=[],
        known_replay_seeds_not_performance=sorted({row["seed"] for row in known}), unknown_unfixed_random_history_not_guaranteed=True))

    # H4の機械的な候補機会を既存Public軌跡で確認。変更後の軌跡は推定しない。
    public_meta = read(ROOT / "experiments/2026-10-15_public-batch-2100-recovery/verification.json")["agents"]["H4"]
    public_path = ROOT / "experiments/2026-10-15_public-batch-2100-recovery" / public_meta["raw_path"]
    assert sha(public_path) == public_meta["raw_sha256"]
    shadow = []
    for index, match in enumerate(read(public_path)[1:], 1):
        flanked, first = set(), {}
        for frame in match["detail"]["logs"]["observations"]:
            for obs in frame["data"].values():
                own, track = obs["own"], obs["escorted"]
                aircraft = int(own[8])
                if aircraft not in (1, 4) or obs["threat"][0] > .5 or min(own[5:8]) < 30:
                    continue
                lane = -90 if aircraft == 1 else 90
                if math.hypot(own[0]+40, own[1]-lane) <= 10:
                    flanked.add(aircraft)
                if aircraft not in flanked and track[0] > .5 and track[4] > 0 and own[9] > 0 and track[5] <= 1 and aircraft not in first:
                    first[aircraft] = dict(time=frame["ptime"], raw_observation_rnorm=track[5], range_km=track[2])
        shadow.append(dict(detail_index=index, color=match["own"], result=match["result"], first_possible_triggers=first))
    save("h4_shadow_support.json", dict(status="posthoc_read_only_not_performance", rule=hypotheses["H4"]["rule"],
        source_sha256=public_meta["raw_sha256"], details=shadow,
        interpretation="機会は既存の勝ち#04の1機だけ。今回の7敗に介入機会なし。H4の先行動作候補にはしない。ルール変更後の性能・将来観測は未測定"))
    print(dict(status="planned_not_started", cold_prefixes=12, diagnostic_matches=20, pilot=8, exploration=160, confirmation=400, final_zip_common=4, LI1_selfplay=1, full_matches_max=593, fresh_seeds=len(fresh)))


if __name__ == "__main__":
    main()
