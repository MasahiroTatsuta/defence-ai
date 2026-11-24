# W2 実ZIP7（2026-11-24）
[設計・合否](design.md)。前提：[W2独立追試720](../2026-11-23_w2-confirmation/result.md) 最終 `noninferior`。
- 提出用ZIP：`learnerr0_w2_v120_20261124_candidate.zip`（Git対象外、`actual_zip.json`、`python3 -B package_actual.py` で作成、SHA dd6683f4…、21flat）。
- 凍結：`python3 -B build.py`（w2_source.zip＝探索とbytes一致、w2_helpers.zip＝探索のhelpers＋c0_reference.py、source_manifest.json）→ `python3 -B make_plan.py` → `release.json`。
- コード：W2探索dirのNotebook・controller・検査器に、D2実ZIP7（experiments/2026-11-22_d2-zip7）と同じ実ZIP用の変更（提出用ZIPの再現・展開、7条件、C0相手、自己対戦の複製、合否・export）を当てた。
- 手元の確認：`python3 -B test_projection.py`、`python3 -B test_analyze.py`（合格）。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`。完了：`all_cases_completion.json` → `python3 -B analyze.py` → 合格なら `python3 -B export.py`。異常：`live/error.json` / `live/post_error.json`。
