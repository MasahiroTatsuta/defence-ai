# P1 実ZIP7（2026-11-20）
[設計・合否](design.md)。前提：[P1独立追試720](../2026-11-19_p1-confirmation/result.md) 最終 `noninferior`。
- 提出用ZIP：`learnerr0_p1_v120_20261120_candidate.zip`（Git対象外、`actual_zip.json`、`python3 -B package_actual.py` で作成）。
- 凍結：`python3 -B build.py`（p1_source.zip＝探索とbytes一致、p1_helpers.zip、source_manifest.json）→ `python3 -B make_plan.py` → `release.json`。
- 手元の確認：`python3 -B test_projection.py`、`python3 -B test_analyze.py`。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`。完了：`all_cases_completion.json` → `python3 -B analyze.py` → 合格なら `python3 -B export.py`。異常：`live/error.json` / `live/post_error.json`。
