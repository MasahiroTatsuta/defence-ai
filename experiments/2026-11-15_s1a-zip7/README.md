# S1a 実ZIP7（2026-11-15）

[設計・合否](design.md)（初回POST前に固定）。追試通過のS1aを、提出用ZIPそのもので7戦（H4/BenchMark/C0の赤青＋自己対戦）完走させ、3秒/7.5GiBを確認する。

- 提出用ZIP：`learnerr0_s1a_v120_20261115_candidate.zip`（Git対象外、SHA・member一覧は`actual_zip.json`）。作成は`package_actual.py`。
- seed：28086001〜28086007（`zip7_seed_binding.json`、監査原本`zip7_seed_audit.json.gz`）。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`。完了票：`all_cases_completion.json`、異常：`live/error.json` / `live/post_error.json`。
- 合否：`python3 -B analyze.py`。合格後の複製：`python3 -B export.py`（submissions/とDesktop、log.md追記。競技投稿はしない）。
- 模擬検査：`python3 -B test_analyze.py`。
