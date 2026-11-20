# W1 実ZIP7 結果（2026-11-21）

判定：**`actual_ZIP7_passed`**（[design.md](design.md) 2章、初回POST前に固定）。7戦error0・再POST0（defence-ai868・869）、全回収・Host独立検査合格。

- 提出用ZIP：`learnerr0_w1_v120_20261121_experimental.zip`（SHA 54d7eebd43f46bf05f3740a616348d7e3cfeb53208b6764d10f43063d1716679、4,565,467 bytes、18 flat）。Kaggle側で作り直したZIPが全bytes一致し、その展開物だけを自軍に使った。`submissions/` とDesktopへ複製済み（`export.json`）。
- 公式制限：1手最大0.700秒、生成＋初回0.719秒、最大RSS 1.098GB（3秒・7.5GiB内）。
- P1の差し替え計247行・W1の差し替え計147行、規則の全行再計算に合格、評価の例外0。

| 相手 | 色 | 自軍の点（診断のみ） | 終了 | P1差し替え | W1差し替え |
|---|---|---|---|---|---|
| H4 | 赤 | .836 | ELIMINATION | 0 | 0 |
| H4 | 青 | .763 | ELIMINATION | 0 | 40 |
| BenchMark | 赤 | .780 | ELIMINATION | 68 | 1 |
| BenchMark | 青 | .212 | ELIMINATION | 0 | 0 |
| C0 | 赤 | .775 | ELIMINATION | 0 | 21 |
| C0 | 青 | .755 | ELIMINATION | 0 | 0 |
| 自己対戦 | 赤 | .282 | ELIMINATION | 179（両陣営） | 85（両陣営） |

得点は各1戦の診断で、強さの証拠ではない（性能標本へ加算0）。

## 次
- 提出枠の案（ユーザー判断・投稿もユーザー）：①S1a（公開実績あり）②W1（P1から入れ替え）。手元の順位は W1 > P1 > S1a（各段階の独立追試で superior）。
- 公開比較：P1／S1aの比較を続ける。W1を公開に投稿する場合は、W1とP1・S1aを同じ期間で比べる。
- 並行：突破役の撃墜による負けの分析から次の案。
