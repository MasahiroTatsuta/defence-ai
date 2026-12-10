# LC 実ZIP7（2026-12-10凍結）

[設計・合否](design.md)。前提：[LC独立追試880](../2026-12-09_lc-confirmation/result.md)の最終判定 `superior`。

- 提出用ZIP `learnerr0_lc_v120_20261210_candidate.zip`（SHA 27f0919d…c525、4,677,309bytes/33flat、Git対象外）。`python3 -B package_actual.py` で作成（S1a〜G2Hの提出ZIP11個とR0を同じ手順で1bit違わず再現できることを先に確認）。
- 凍結：`build.py`（lc_source.zip 等は探索・追試と bytes一致を照合、helpers に c0_reference.py を足して `lc_helpers.zip`）→ `make_plan.py` → `test_projection.py`（`local_checks.json`）・`test_analyze.py`・`test_slot_gate.py`・`test_launch_retry.py` → `make_release.py`（`release.json`）。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。先頭 `actual_ZIP_0`（1戦）の全回収・Host独立検査に合格してから `actual_ZIP_1`（6戦）。
- 完了は `all_cases_completion.json` → `python3 -B analyze.py` → 合格なら `python3 -B export.py` → 提出枠の案（ユーザー判断、投稿はユーザー）。
- 回収が `lastRunTime` の食い違いで止まったら `tools/refetch_interrupted.py <attempt> <controller pid>`（凍結外、LC追試で使った手順）。
