# 実行データのRelease退避（2026-11-26）

一区切りごとの約束（AGENTS.md）どおり、完了した実行dirのGit対象外ファイル（回収原票・凍結ZIP・候補ZIP・提出用ZIP）を2GB未満のZIPに分け、非公開Release `runs-2026-11-26` へ上げた。Releaseから取り直して、ZIPのSHAと全memberのSHAを台帳（`ledger.json`）と照合済み。**手元のファイルは消していない**。秘密情報らしい名前のファイルは0件。

| ZIP | bytes | member | 中身 |
|---|---:|---:|---|
| runs-2026-11-26-part1.zip | 791,890,246 | 22,273 | Q1探索540、Q1独立追試720 |
| runs-2026-11-26-part2.zip | 363,245,280 | 9,725 | Q1 source、Q1実ZIP7、`submissions/learnerr0_q1_v120_20261125_experimental.zip`、L1 source、L1探索540 |

作成：`python3 -B archive.py run`（[前回](../2026-11-24_run-archive/README.md)と同じ手順。build → upload → 取り直し照合、失敗したら止まる）。
