# P1 実ZIP7 結果（2026-11-20 00:52 JST）

判定：**`actual_ZIP7_passed`**（[design.md](design.md) 2章、初回POST前に固定）。7戦error0・再POST0（defence-ai831・832）、全回収・Host独立検査合格。

- 提出用ZIP：`learnerr0_p1_v120_20261120_experimental.zip`（SHA 082d7788f52462612583def85bf0ec995e5b6c3108b40fb5153b88bc6b57b61d、4,560,350 bytes、17 flat）。Kaggle側で同じ手順で作り直したZIPが全bytes一致し、その展開物だけを自軍に使った。`submissions/` とDesktopへ複製済み（`export.json`）。
- 公式制限：1手最大0.660秒、生成＋初回0.679秒、最大RSS 1.079GB（3秒・7.5GiB内）。
- P1の差し替え：計138行、規則の全行再計算に合格、評価の例外0。

| 相手 | 色 | 自軍の点（診断のみ） | 終了 | 差し替え行 |
|---|---|---|---|---|
| H4 | 赤 | .871 | ELIMINATION | 0 |
| H4 | 青 | .786 | ELIMINATION | 0 |
| BenchMark | 赤 | .800 | ELIMINATION | 11 |
| BenchMark | 青 | .825 | ELIMINATION | 8 |
| C0 | 赤 | .755 | ELIMINATION | 35 |
| C0 | 青 | .241 | ELIMINATION | 1 |
| 自己対戦 | 赤 | .273 | ELIMINATION | 83（両陣営） |

得点は各1戦の診断で、強さの証拠ではない（性能標本へ加算0）。

## 次
- 提出2枠の案（ユーザー判断・投稿もユーザー）：①S1a（`learnerr0_s1a_v120_20261115_experimental.zip`、公開実績あり）②P1（このZIP、R0と入れ替え）。
- 並行：W1（[設計](../2026-11-19_w1-design/design.md)、土台P1）の実装・seed監査・探索540。
