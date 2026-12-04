# G2H 実ZIP7（2026-12-04凍結）

[設計・合否](design.md)。前提：[G2H独立追試720](../2026-12-04_g2-confirmation/result.md)の最終判定 `superior`。

- 提出用ZIP `learnerr0_g2h_v120_20261204_candidate.zip`（SHA a5a5dace…4e2c、4,629,901bytes/28flat、Git対象外）。`python3 -B package_actual.py` で作成（R0〜S3の提出ZIP11個を同じ手順で1bit違わず再現できることを先に確認）。
- 凍結：`build.py`（g2_source.zip 等は探索・追試とbytes一致を照合、helpersに c0_reference.py を足して `g2z_helpers.zip`）→ `make_plan.py` → `test_projection.py`（`local_checks.json`）・`test_analyze.py` → `release.json`。
- 実行・再開：`python3 -B control.py`（POST済みは再POSTしない）。先頭 `actual_ZIP_0`（1戦）の全回収・Host独立検査に合格してから `actual_ZIP_1`（6戦）。
- 完了は `all_cases_completion.json` → `python3 -B analyze.py` → 合格なら `python3 -B export.py`（submissions/・Desktopへ複製、log.md）→ 提出枠の案（ユーザー判断、投稿はユーザー）。異常は `live/error.json`／`post_error.json`。
- 回収の停止の見張り：凍結外の `tools/recovery_stall_watch.py`。`lastRunTime` の食い違いで止まったら、G2追試（confirmation_5・18）と同じく原票を退避して同じ版を取り直し、bytes一致を照合する。
