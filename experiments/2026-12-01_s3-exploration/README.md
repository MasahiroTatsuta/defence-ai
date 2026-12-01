# S3 探索540（2026-12-01凍結、土台Q2）

[設計](../2026-12-01_s3-design/design.md)（2026-12-01固定。judge.py は `../2026-12-01_s3-design/judge.py`、SHA 067d823c…1b97、検査 `test_judge.py` 37項目、`analyze.py` の `JUDGE_SHA256` に記入済み）。[実装](../2026-12-01_s3-source/README.md)の腕 **S3**（Q2の旗＋`ESCORT_RANGE_BY_ALTITUDE=True`・`STRIKER_HOLD_ALTITUDE_M=12000.0`）を使う。

- 土台・相手：設計3章どおりQ2。相手HはQ2の提出用ZIP（`learnerr0_q2_v120_20261130`、SHA adb786d8…1c36、Q2実ZIP7合格）をKaggle側で同一SHAに再現して使う。
- Agent・計測：Q2探索dir（experiments/2026-11-30_q2-exploration）のコードを複製し、腕の組（Q2・S3）、Hの相手（Q2）、S3の記録・検査を替えた。
  - `helpers/s3_verify.check_match`：S3の腕は (a) 高度保持の全行再計算 → pitch を戻す → Q2の全行再計算 → target を戻す → E1を「高度で決めた上限」で全行再計算 → target を戻す → 土台の `l2_verify`（L2→Q1→W2→W1/D2…）。Q2の腕は、S3の記録・高度の上限の記録が無く pitch がNNのままであることを確かめてから `q2_verify` をそのまま使う。
  - 両腕で、D2・W1・W2・Q1・L2・E1・Q2 の記録が全行にあり例外0であること、S3の腕で s3 の記録が全行にあり例外0であることを `verify.py` で確かめる。
- カード：15job×36戦＝540戦。seed s_u＝28221001+u、u_u＝28222001+u（追試 28223001〜060／28224001〜060、実ZIP7 28226001〜007）。監査・予約は `s3_seed_binding.json`（265,886ファイル・ZIP内8,604項目で衝突0）。G＝s_u×{B26,A25}×{赤,青}×{Q2,S3}、H＝{s_u,u_u}×{赤,青}でS3対Q2。
- 進め方：先頭job `exploration_0` の全回収・Host独立検査（規則の全行再計算、例外0、S3の24試合で (1) 高度保持の差し替えが平均40行以上、(2) そのうち180秒以降の突破役の高度の中央値〈24試合まとめ〉が10,000m以上）に合格してから、残り14jobを最大5並列。期限12/07 23:59 JST。
- 判定（`analyze.py`）：`judge_stage(records,'exploration',S3の高度保持の差し替え行/試合,その行のうち180秒以降の突破役の高度の中央値)`。補助集計：公式の発射数・命中数・命中率、勝ちの点と時刻の中央値、900秒以上の試合、E1の差し替えと40km超で残した護衛の航跡、Q1・Q2・L2の差し替え、突破役の介入中の行の数と高度（Q2の腕でも）。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。完了は `all_cases_completion.json` → `python3 -B analyze.py`（`superior`／`noninferior` → 独立追試720、`stop_S3` → 次の案）。異常は `live/error.json`／`post_error.json`。回収の停止は凍結外の `tools/recovery_stall_watch.py` でも見張る。

## 手元検査（POST前）
- `test_check_local.py`：Q2探索で記録されたQ2の試合（Gブロック）で、Notebook内の検査（`s1_check` → `s3_verify`）を手元実行。Q2の記録は土台Q2として合格。同じ記録をS3の形へ変換（(b)の上限→Q2を当て直し→(a)、deployが使うpitchも差し替え）すると合格し、差し替え行が一致。違反18種（S3の記録をQ2として検査、介入していない行・支援機のpitch変更、記録の高度・nn_pitch・上限の改変、deployのpitchが古いまま、s3の記録の欠落、上限の記録が無いE1、低空で40〜60kmの護衛を残した記録、保持高度11km／13km・区切り500m／1,000m・上限の高度0m／2,000mで作った記録など）をすべて拒否。Q2の実記録に(a)を当てた見込みは **191.6行/試合**（36試合、最小75、最大396。基準40）。実際のS3では突破役が高く飛ぶので(b)の行も変わる（Q2の記録では高度10,000m以上で上限60kmになる行は試合の始めの16行だけ）。
- `test_local.py`：全15jobのカード構造を通し、欠け・seed違い・相手違い・腕違い等10種を拒否。analyze → judge の流れ（仕組みの確認(1)(2)のどちらかが欠けると mechanism_ok が偽）と、得点・命中率の不一致・重複の拒否を合成データで確認。
- `test_projection.py`：Notebookの組立てで、Q2・S3の腕が候補ZIPのmembersと一致し、相手Q2のZIPがQ2の提出用ZIPとbytes一致。`test_tolerance.py` 合格。
- 凍結：`s3_source.zip`（SHA b1121b07…5d4c）・`s3_helpers.zip`・`source_manifest.json`・`plan.json`、全ファイルのSHAは `release.json`。
