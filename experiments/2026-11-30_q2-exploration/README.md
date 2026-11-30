# Q2 探索540（2026-11-30凍結、土台E1）

[設計](../2026-11-30_q2-design/design.md)（2026-11-30固定。judge.py は `../2026-11-30_q2-design/judge.py`、SHA bb0bc3c6…9146、検査 `test_judge.py` 31項目、`analyze.py` の `JUDGE_SHA256` に記入済み）。[実装](../2026-11-30_q2-source/README.md)の腕 **Q2**（E1の旗＋`STRIKER_CLOSING_DISCIPLINE=True`）を使う。

- 土台・相手：設計3章どおりE1。相手HはE1の提出用ZIP（`learnerr0_e1_v120_20261129`、SHA e1dc7aa3…2c9c、E1実ZIP7合格）をKaggle側で同一SHAに再現して使う。
- Agent・計測：E1探索dir（experiments/2026-11-28_e1-exploration）のコードを複製し、腕の組（E1・Q2）と、Q2の記録・検査（`helpers/q2_verify.check_match`：Q2の全行再計算の後、target をQ2の前へ戻した行で `e1_verify` が土台E1の規則〈E1→L2→Q1→…〉を再計算）、Hの相手（E1）を替えた。両腕でE1の記録が全行にあり例外0であることも `verify.py` で確かめる。
- カード：15job×36戦＝540戦。seed s_u＝28211001+u、u_u＝28212001+u（追試 28213001〜060／28214001〜060、実ZIP7 28216001〜007）。監査・予約は `q2_seed_binding.json`。G＝s_u×{B26,A25}×{赤,青}×{E1,Q2}、H＝{s_u,u_u}×{赤,青}でQ2対E1。
- 進め方：先頭job `exploration_0` の全回収・Host独立検査（規則の全行再計算、例外0、Q2の24試合で差し替え平均5行以上）に合格してから、残り14jobを最大5並列。期限12/06 23:59 JST。
- 判定（`analyze.py`）：`judge_stage(records,'exploration',Q2の差し替え行/試合)`。補助集計：公式の発射数・命中数・命中率、勝ちの点、900秒以上の試合、Q2の差し替え（離れていく航跡・自機MWS中）、E1・Q1の差し替え。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。完了は `all_cases_completion.json` → `python3 -B analyze.py`（`superior`／`noninferior` → 独立追試720、`stop_Q2` → 次の案）。異常は `live/error.json`／`post_error.json`。回収の停止は凍結外の `tools/recovery_stall_watch.py` でも見張る。

## exploration_11 の回収の停止と取り直し（2026-11-30）
- 回収が 11/30 03:09 UTC に631原票のうち80ファイルで止まった。原因はE1探索 exploration_4 と同じで、Kaggleの metadata の `lastRunTime` が保存済みの値と違い `refuse overwrite of original API snapshot` で止まった。凍結外の見張り `tools/recovery_stall_watch.py` が30分で通知した。
- 途中の原票は消さずに `runs/exploration_11_01/job01/recovered_interrupted_20261130T0309Z` へ退避した（エラー記録は `recovery_error_lastRunTime_20261130T0309Z.json`）。controllerが同じ版を取り直し、全631原票を回収、Host独立検査に合格した（03:46 UTC）。
- 照合（`compare_interrupted.py` → `runs/exploration_11_01/job01/interrupted_recovery_compare.json`）：退避した75ファイルはすべて取り直し側とbytes一致、API snapshot は `lastRunTime` 以外の全項目一致、取り直し側は掲載626ファイルすべて。対戦の再POST・seed・コードの変更はない。
