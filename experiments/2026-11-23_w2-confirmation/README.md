# W2 独立追試720（2026-11-23準備、土台D2）

[設計](../2026-11-23_w2-design/design.md)（2026-11-23固定。judge.py は `../2026-11-23_w2-design/judge.py`、SHA 4563f34c…0c15、検査 `test_judge.py` 31項目、`analyze.py` の `JUDGE_SHA256` に記入済み）。[実装](../2026-11-23_w2-source/README.md)の腕 **W2D**（土台D2、旗 `SUPPORT_ALTITUDE_HOLD=False`・`SUPPORT_AMMO_RESERVE=True`）を使う版。

- 土台：設計3章どおりN1の最終判定で決め、N1探索540が `stop_N1`（[結果](../2026-11-23_n1-exploration/result.md)）だったので **D2**。相手HはD2の提出用ZIP（SHA 6e06408b…83a7）。
- Agent・計測：N1探索dir（experiments/2026-11-23_n1-exploration）のコードを複製し、腕の組（D2・W2）、W2の記録・検査（`helpers/w2_verify.check_match`：支援機の弾温存の全行再計算、土台D2の担当・W1の弾温存は target をW2の前へ戻した行で再計算、N1の記録が無いこと）、Hの相手（D2の提出用ZIP）を替えた。
- カード：15job×36戦＝540戦。seed s_u＝28161001+u、u_u＝28162001+u（追試 28163001〜060／28164001〜060、実ZIP7 28166001〜007）。173,610ファイル・ZIP内7,638項目で監査・予約済み（`w2_seed_binding.json`）。G＝s_u×{B26,A25}×{赤,青}×{D2,W2}、H＝{s_u,u_u}×{赤,青}でW2対D2。
- 進め方：先頭job `exploration_0` の全回収・Host独立検査（規則の全行再計算、例外0、W2の24試合で温存が平均5行以上）に合格してから、残り14jobを最大5並列。期限11/28 23:59 JST。
- 判定（`analyze.py`）：`judge_stage(records,'exploration',W2の1試合あたりの温存の行数)`。補助集計：D2担当行で担当機の残弾0の割合、900秒以上の試合の数と勝ち。
- 手元の事前確認（合格）：`test_local.py`（構造の改変10種を拒否）、`test_check_local.py`（D2探索の実記録をW2へ変換して合格。D2として検査・突破役の温存・D2担当の温存・残弾3発での温存・護衛の航跡・侵入航跡での温存・nn_targetの改変・温存3発の記録は不合格。見込み17.4行/試合、36試合、最小0・最大115）、`test_tolerance.py`。`test_projection.py` は凍結（`build.py`）の後。
- 凍結（2026-11-23）：`build.py`（frozen）→ `make_plan.py` → `test_projection.py` 合格（D2・W2Dが候補ZIPと一致、相手D2は提出用ZIPと同一bytes）→ `release.json`（全ファイルのSHAを固定、POSTのたびに照合）。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。完了は `all_cases_completion.json` → `python3 -B analyze.py`（`superior`／`noninferior` → 独立追試720、`stop_W2` → 次の案）。異常は `live/error.json`／`post_error.json`。

## 独立追試としての違い
探索540の判定 `noninferior`（[結果](../2026-11-23_w2-exploration/result.md)）を受けて行う。探索dirと同じコード・同じ `w2_source.zip`・`w2_helpers.zip`・`source_manifest.json`・`w2_seed_binding.json`（bytes一致を `cmp` で確認）で、`stage.py`（`PHASE='confirmation'`、60 unit、20job）・`clock.json`（11/30 23:59 JST）・`README.md`・`plan.json` だけが違う。seedは s_u＝28163001+u、u_u＝28164001+u（予約済み）。先頭job `confirmation_0` の全回収・検査（W2の24試合で温存5行/試合以上）に合格してから残り19jobを最大5並列。判定は `judge_stage(records,'confirmation',…)` と、探索との弱いほう `final_label`。最終 `superior`／`noninferior` → 実ZIP7（seed 28166001〜007）、`stop_W2` → 次の案。
