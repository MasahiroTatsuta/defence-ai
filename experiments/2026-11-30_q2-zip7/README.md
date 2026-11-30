# Q2 実ZIP7（2026-12-01）
[設計・合否](design.md)。前提：[Q2独立追試720](../2026-11-30_q2-confirmation/result.md) 最終 `noninferior`。
- 提出用ZIP：`learnerr0_q2_v120_20261130_candidate.zip`（Git対象外、`actual_zip.json`、`python3 -B package_actual.py` で作成、SHA adb786d8…1c36、4,612,191bytes、26flat）。
- 凍結：`python3 -B build.py`（q2_source.zip＝探索とbytes一致、q2_helpers.zip＝探索のhelpers＋c0_reference.py、source_manifest.json）→ `python3 -B make_plan.py` → `release.json`。
- コード：E1実ZIP7dir（experiments/2026-11-29_e1-zip7）のNotebook・合否・検査器を、腕をE1→Q2（土台E1）に替えて写した。build の凍結部分・controller等はQ2探索dirと同一bytes（build.py・launch.pyの説明行を除く）。
- 手元の確認：`python3 -B test_projection.py`（再現ZIPが提出用ZIPと全bytes一致、候補ZIPと全member一致）、`python3 -B test_analyze.py`（24項目の拒否）とも合格。
- seed 28216001〜007（Q2探索dirで監査・予約済み）。期限12/06 23:59 JST。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`、回収の停止は `tools/recovery_stall_watch.py`。完了：`all_cases_completion.json` → `python3 -B analyze.py` → 合格なら `python3 -B export.py`。異常：`live/error.json` / `live/post_error.json`。
