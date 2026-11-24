# 実行データのRelease退避（2026-11-24）

一区切りごとの約束（AGENTS.md）どおり、完了した実行dirのGit対象外ファイル（回収原票・凍結ZIP・提出用ZIP）を2GB未満のZIPに分け、非公開Release `runs-2026-11-24` へ上げた。Releaseから取り直して、ZIPのSHAと全memberのSHAを台帳（`ledger.json`）と照合済み。**手元のファイルは消していない**。

| ZIP | bytes | member | 中身 |
|---|---:|---:|---|
| runs-2026-11-24-part1.zip | 674,293,476 | 21,593 | N1探索540、W2探索540 |
| runs-2026-11-24-part2.zip | 464,792,703 | 12,901 | W2独立追試720、W2実ZIP7、`submissions/learnerr0_w2_v120_20261124_experimental.zip` |

作成：`python3 -B archive.py run`（build → upload → 取り直し照合、失敗したら止まる）。
