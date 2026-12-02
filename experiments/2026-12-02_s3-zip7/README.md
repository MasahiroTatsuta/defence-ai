# S3 実ZIP7（2026-12-02）
[設計・合否](design.md)。前提：[S3独立追試720](../2026-12-02_s3-confirmation/result.md) 最終 `superior`。
- 提出用ZIP：`learnerr0_s3_v120_20261202_candidate.zip`（Git対象外、`actual_zip.json`、`python3 -B package_actual.py` で作成、SHA f8150fcb…2880、4,623,024bytes、27flat）。
- 凍結：`python3 -B build.py`（s3_source.zip＝探索とbytes一致、s3_helpers.zip＝探索のhelpers＋c0_reference.py、source_manifest.json）→ `python3 -B make_plan.py` → `release.json`。
- コード：Q2実ZIP7dir（experiments/2026-11-30_q2-zip7）のNotebook・合否・検査器を、腕をQ2→S3（土台Q2）に替えて写した。build の凍結部分はS3探索dirと同じ処理。controller等はQ2実ZIP7・S3探索dirと同一bytes（control.py・launch.pyの表示文字列を除く）。
- 手元の確認：`python3 -B test_projection.py`（再現ZIPが提出用ZIPと全bytes一致、候補ZIPと全member一致）と `python3 -B test_analyze.py`（26項目の拒否）に合格。
- seed 28226001〜007（S3探索dirで監査・予約済み）。期限12/06 23:59 JST。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。
- 通知：`wait_event.py`。回収の停止は `tools/recovery_stall_watch.py` で見張る。
- 完了：`all_cases_completion.json` → `python3 -B analyze.py` → 合格なら `python3 -B export.py`。
- 異常：`live/error.json` / `live/post_error.json`。
