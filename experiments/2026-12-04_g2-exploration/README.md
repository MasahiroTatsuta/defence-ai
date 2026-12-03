# G2H 探索（守り役を高度12,000mに保つ、判定J2）の実行dir

設計・判定式：[design.md](../2026-12-03_g2-design/design.md)・[judge.py](../2026-12-03_g2-design/judge.py)（SHAは `release.json`、初回POST前に固定）。実装：[g2-source](../2026-12-03_g2-source/README.md)。

- **組の決め方**：V2の完了（`experiments/2026-12-03_v2-screen/analysis.json`）の後に `python3 -B decide_config.py` を1回だけ実行し、design.md 3章の規則（V2の結果を見る前に固定）で `g2_config.json`（土台・候補・速攻型の相手）を決める。土台S3Gなら候補G2H、土台L1なら候補L1H。
- 1 unit＝18戦：G（{土台, 候補} × {速攻型（2つなら s_u、1つならその相手を s_u・u_u）, B26, A25} × {赤, 青}＝16）＋H（候補対土台 × {赤, 青}＝2）。job j は unit 2j・2j+1 の36戦。探索 30 unit（15job、540戦）。seed は `g2_seed_binding.json`（監査・予約済み、探索 28241001〜030／28242001〜030、追試 28243001〜040／28244001〜040、実ZIP7 28246001〜007）。
- 腕・相手は Kaggle側で R0の13ファイル＋追加・変更ファイルから組み、全memberのSHAを照合する（土台はV2の腕と同じmember、候補は g2-source の候補ZIP、速攻型はV2の相手と同じmember、B26・A25はS3探索と同じ projection）。試合ごとに組んだ相手のmemberのSHAを `opponent_binding.json` に残し、Hostが照合する。
- 記録・検査：S3探索と同じ（s1_worker・d1_replay・check_result、全API原票、公式制限、NN行動の厳密再生〈こちらと相手の2つ〉）に、規則の全行再計算（`helpers/s1_check.py` → `g2_verify`：S1・P1/D2・W1・W2・Q1・〈E1・Q2〉・L1/L2・〈S3(a)〉・G2H）。
- 先頭job `exploration_0` の全回収・Host独立検査（候補の20試合で G2Hの差し替えが平均40行以上、その180秒以降の守り役の高度の中央値10,000m以上）に合格してから、残り14jobを最大5並列（`python3 -B control.py`）。再試行は2jobまで。期限 12/08 23:59 JST（`clock.json`）。
- 完了は `all_cases_completion.json` → `python3 -B analyze.py`（`judge.judge_stage`）。`superior`／`noninferior` → 独立追試720（40 unit）、`stop_G2` → 次の案。止まっていたら `python3 -B control.py`（POST済みのjobは再POSTしない）。回収の停止は `tools/recovery_stall_watch.py` でも見張る。

凍結の手順：`decide_config.py` → `seed_audit.py`（済み）→ `build.py` → `make_plan.py` → `analyze.py` の `JUDGE_SHA256` を固定 → `test_projection.py`（`local_checks.json`）→ `release.json` → `control.py`。
