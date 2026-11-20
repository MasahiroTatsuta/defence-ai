# W1 実ZIP7（2026-11-21）
[設計・合否](design.md)。前提：[W1独立追試720](../2026-11-20_w1-confirmation/result.md) 最終 `noninferior`。
- 提出用ZIP：`learnerr0_w1_v120_20261121_candidate.zip`（Git対象外、`actual_zip.json`、`python3 -B package_actual.py` で作成）。
- 凍結：`python3 -B build.py`（w1_source.zip＝探索とbytes一致、w1_helpers.zip、source_manifest.json）→ `python3 -B make_plan.py` → `release.json`。
- 手元の確認：`python3 -B test_projection.py`、`python3 -B test_analyze.py`。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`。完了：`all_cases_completion.json` → `python3 -B analyze.py` → 合格なら `python3 -B export.py`。異常：`live/error.json` / `live/post_error.json`。
