# SPR 実ZIP7 結果（2026-12-14 15:58 JST 完了）

**`actual_ZIP7_passed`**：提出用ZIP `learnerr0_spr_v120_20261213_candidate.zip`（SHA 93a1b595…、4,715,193bytes/36flat）を Kaggle 上で同じ手順で作り直し（SHA 一致）、その展開物だけで7戦。全API原票を回収し Host で独立検査（規則の全行再計算・NNの行動の再生を含む）。

- 7戦 error 0。1手の最大 0.751秒、生成＋初回 0.773秒、最大RSS 1.13GB（制限 3秒・7.5GiB）。
- SPR の段は7戦とも働いた（sprint 行 1044、行動を変えた行 980、横へ避けた行 70）。HG は1戦だけ、HR は7戦とも gate が開かなかった（相手に速攻型がいない組）。得点は診断のみで合否に使わない。
- 書き出し：`submissions/learnerr0_spr_v120_20261213_experimental.zip` と Desktop（`export.json`、`submissions/log.md`）。競技への投稿はしていない（投稿はユーザー）。

| 試合 | seed | 相手 | 色 | 得点 | 終わり方 | 1手最大(秒) | RSS(GB) | SPR変更行 | 横へ避けた行 |
|---|---|---|---|---|---|---|---|---|---|
| Z0_H4_Red_SPR | 28396001 | H4 | Red | 0.829 | ELIMINATION | 0.635 | 1.07 | 126 | 0 |
| Z1_H4_Blue_SPR | 28396002 | H4 | Blue | 0.880 | ELIMINATION | 0.571 | 1.09 | 128 | 0 |
| Z2_BenchMark_Red_SPR | 28396003 | BenchMark | Red | 0.786 | ELIMINATION | 0.751 | 1.10 | 121 | 20 |
| Z3_BenchMark_Blue_SPR | 28396004 | BenchMark | Blue | 0.743 | ELIMINATION | 0.412 | 1.06 | 124 | 7 |
| Z4_C0_Red_SPR | 28396005 | C0 | Red | 0.727 | ELIMINATION | 0.602 | 1.10 | 120 | 0 |
| Z5_C0_Blue_SPR | 28396006 | C0 | Blue | 0.800 | ELIMINATION | 0.659 | 1.08 | 119 | 0 |
| Z6_self_Red_SPR | 28396007 | self | Red | 0.790 | ELIMINATION | 0.622 | 1.13 | 242 | 43 |

途中の出来事：匿名行6つで約半日止まり 12/14 15:3x に再開（[SPR の試験の incidents](../2026-12-13_spr-screen/incidents.md)）。凍結前に build.py の腕の名前の取り違えを直した（README）。
