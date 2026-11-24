# Q1 探索540（2026-11-24凍結、土台W2）

[設計](../2026-11-24_q1-design/design.md)（2026-11-24固定。judge.py は `../2026-11-24_q1-design/judge.py`、SHA 9af41679…2c43、検査 `test_judge.py` 31項目、`analyze.py` の `JUDGE_SHA256` に記入済み）。[実装](../2026-11-24_q1-source/README.md)の腕 **Q1**（W2の提出用ZIPの旗＋`SUPPORT_CLOSING_DISCIPLINE=True`）を使う。

- 土台：設計3章どおり、通過した最新の案W2。相手HはW2の提出用ZIP（`learnerr0_w2_v120_20261124`、SHA dd6683f4…05ec、W2実ZIP7合格）をKaggle側で同一SHAに再現して使う。
- Agent・計測：W2探索dir（experiments/2026-11-23_w2-exploration）のコードを複製し、腕の組（W2・Q1）、Q1の記録・検査（`helpers/q1_verify.check_match`：接近速度の規律の全行再計算。土台W2の規則は target をQ1の前へ戻した行で `w2_verify` が再計算）、Hの相手（W2の提出用ZIP）を替えた。
- カード：15job×36戦＝540戦。seed s_u＝28171001+u、u_u＝28172001+u（追試 28173001〜060／28174001〜060、実ZIP7 28176001〜007）。193,641ファイル・ZIP内7,790項目で監査・予約済み（`q1_seed_binding.json`）。G＝s_u×{B26,A25}×{赤,青}×{W2,Q1}、H＝{s_u,u_u}×{赤,青}でQ1対W2。
- 進め方：先頭job `exploration_0` の全回収・Host独立検査（規則の全行再計算、例外0、Q1の24試合で差し替えが平均15行以上）に合格してから、残り14jobを最大5並列。期限11/29 23:59 JST。
- 判定（`analyze.py`）：`judge_stage(records,'exploration',Q1の1試合あたりの差し替えの行数)`。補助集計：公式の発射数・命中数、900秒以上の試合、Q1の差し替えの内訳（D2担当・離れていく航跡・MWS中）、W2の温存行（両腕）。
- 手元の事前確認（合格）：`test_local.py`（構造の改変10種を拒否）、`test_check_local.py`（W2探索の実記録をQ1へ変換して合格。W2として検査・突破役・護衛の航跡・接近300m/s以上での差し替え・nn_targetの改変・接近速度の改変・閾値450の記録・W2の記録の欠落は不合格。見込み65.5行/試合、36試合、最小11・最大260）、`test_tolerance.py`。
- 凍結（2026-11-24）：`build.py`（frozen）→ `make_plan.py` → `test_projection.py` 合格（W2・Q1が候補ZIPと一致、相手W2は提出用ZIPと同一bytes）→ `release.json`（全ファイルのSHAを固定、POSTのたびに照合）。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。完了は `all_cases_completion.json` → `python3 -B analyze.py`（`superior`／`noninferior` → 独立追試720、`stop_Q1` → 次の案）。異常は `live/error.json`／`post_error.json`。
