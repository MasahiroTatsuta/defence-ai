# E1 探索540（2026-11-28凍結、土台L2）

[設計](../2026-11-28_e1-design/design.md)（2026-11-28固定。judge.py は `../2026-11-28_e1-design/judge.py`、SHA bea219ea…0580、検査 `test_judge.py` 31項目、`analyze.py` の `JUDGE_SHA256` に記入済み）。[実装](../2026-11-28_e1-source/README.md)の腕 **E1**（L2の旗＋`ESCORT_RANGE_HOLD=True`）を使う。

- 土台・相手：設計3章どおりL2。相手HはL2の提出用ZIP（`learnerr0_l2_v120_20261128`、SHA 42157d50…97bc4、L2実ZIP7合格）をKaggle側で同一SHAに再現して使う。
- Agent・計測：L2探索dir（experiments/2026-11-27_l2-exploration）のコードを複製し、腕の組（L2・E1）と、E1の記録・検査（`helpers/e1_verify.check_match`：E1の全行再計算の後、target をE1の前へ戻した行で `l2_verify` が土台L2の規則を再計算）、Hの相手（L2）を替えた。L2の「切り替え前の一致」の検査は外した（E1は早い時刻からtargetを変えるので、試合は早くから分かれる）。
- カード：15job×36戦＝540戦。seed s_u＝28201001+u、u_u＝28202001+u（追試 28203001〜060／28204001〜060、実ZIP7 28206001〜007）。監査・予約は `e1_seed_binding.json`。G＝s_u×{B26,A25}×{赤,青}×{L2,E1}、H＝{s_u,u_u}×{赤,青}でE1対L2。
- 進め方：先頭job `exploration_0` の全回収・Host独立検査（規則の全行再計算、例外0、E1の24試合で差し替え平均20行以上）に合格してから、残り14jobを最大5並列。期限12/05 23:59 JST。
- 判定（`analyze.py`）：`judge_stage(records,'exploration',E1の差し替え行/試合)`。補助集計：公式の発射数・命中数・命中率、勝ちの点、900秒以上の試合、E1の差し替え（突破役／支援機）。
- 手元の事前確認：`test_local.py`、`test_check_local.py`（`test_check_local.log`：L2探索の実記録をE1へ変換して合格、違反10種を拒否、見込み78.2行/試合）、`test_tolerance.py`、`test_projection.py`。
- 凍結（2026-11-28）：`build.py` → `e1_source.zip`（SHA 479a359a…）・`e1_helpers.zip`（SHA c7b027ae…）→ `make_plan.py` → 上の検査 → `release.json`（全ファイルのSHAを固定、POSTのたびに照合）。seed監査は233,076ファイル・ZIP内8,198項目で衝突0。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。完了は `all_cases_completion.json` → `python3 -B analyze.py`（`superior`／`noninferior` → 独立追試720、`stop_E1` → 次の案）。異常は `live/error.json`／`post_error.json`。
