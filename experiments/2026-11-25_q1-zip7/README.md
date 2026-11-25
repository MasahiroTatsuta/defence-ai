# Q1 実ZIP7（2026-11-25）
[設計・合否](design.md)。前提：[Q1独立追試720](../2026-11-24_q1-confirmation/result.md) 最終 `noninferior`。
- 提出用ZIP：`learnerr0_q1_v120_20261125_candidate.zip`（Git対象外、`actual_zip.json`、`python3 -B package_actual.py` で作成、SHA 5a4cd865…、22flat）。
- 凍結：`python3 -B build.py`（q1_source.zip＝探索とbytes一致、q1_helpers.zip＝探索のhelpers＋c0_reference.py、source_manifest.json）→ `python3 -B make_plan.py` → `release.json`。
- コード：W2実ZIP7dir（experiments/2026-11-24_w2-zip7）のNotebook・controller・検査器・合否を、腕をW2→Q1（土台W2）に替えて写した。helpersはQ1探索と同一bytes＋c0_reference.py。
- 手元の確認：`python3 -B test_projection.py`、`python3 -B test_analyze.py`（合格）。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`。完了：`all_cases_completion.json` → `python3 -B analyze.py` → 合格なら `python3 -B export.py`。異常：`live/error.json` / `live/post_error.json`。
