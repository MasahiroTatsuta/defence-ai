# E1 実ZIP7（2026-11-29）
[設計・合否](design.md)。前提：[E1独立追試720](../2026-11-29_e1-confirmation/result.md) 最終 `noninferior`。
- 提出用ZIP：`learnerr0_e1_v120_20261129_candidate.zip`（Git対象外、`actual_zip.json`、`python3 -B package_actual.py` で作成、SHA e1dc7aa3…、25flat）。
- 凍結：`python3 -B build.py`（e1_source.zip＝探索とbytes一致、e1_helpers.zip＝探索のhelpers＋c0_reference.py、source_manifest.json）→ `python3 -B make_plan.py` → `release.json`。
- コード：L2実ZIP7dir（experiments/2026-11-28_l2-zip7）のNotebook・合否・検査器を、腕をL2→E1（土台L2）に替えて写した。build の凍結部分・controller等はE1探索dirと同一bytes（build.py・launch.pyの説明行を除く）。
- 手元の確認：`python3 -B test_projection.py`、`python3 -B test_analyze.py`（合格）。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`、回収の停止は `tools/recovery_stall_watch.py`。完了：`all_cases_completion.json` → `python3 -B analyze.py` → 合格なら `python3 -B export.py`。異常：`live/error.json` / `live/post_error.json`。
