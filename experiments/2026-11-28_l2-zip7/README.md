# L2 実ZIP7（2026-11-28）
[設計・合否](design.md)。前提：[L2独立追試720](../2026-11-27_l2-confirmation/result.md) 最終 `noninferior`。
- 提出用ZIP：`learnerr0_l2_v120_20261128_candidate.zip`（Git対象外、`actual_zip.json`、`python3 -B package_actual.py` で作成、SHA 42157d50…、24flat）。
- 凍結：`python3 -B build.py`（l2_source.zip＝探索とbytes一致、l2_helpers.zip＝探索のhelpers＋c0_reference.py、source_manifest.json）→ `python3 -B make_plan.py` → `release.json`。
- コード：Q1実ZIP7dir（experiments/2026-11-25_q1-zip7）のNotebook・controller・検査器・合否を、腕をQ1→L2（土台Q1）に替えて写した。helpersはL2探索と同一bytes＋c0_reference.py。buildの凍結部分はL2探索dirと同じ処理。
- 手元の確認：`python3 -B test_projection.py`、`python3 -B test_analyze.py`（合格）。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`。完了：`all_cases_completion.json` → `python3 -B analyze.py` → 合格なら `python3 -B export.py`。異常：`live/error.json` / `live/post_error.json`。
