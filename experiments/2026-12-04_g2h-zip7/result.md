# G2H 実ZIP7の結果：合格（2026-12-04 20:22 JST 完了）

[設計・合否](design.md)（初回POST前に固定）。`python3 -B analyze.py` → `analysis.json`、`python3 -B export.py` → `export.json`。

- 2job（defence-ai1226：1戦、defence-ai1227：6戦）、7戦すべて全回収・Host独立検査に合格（原票157ファイル・4.8MB）。再試行0、回収の停止0。
- 提出用ZIP：`learnerr0_g2h_v120_20261204_experimental.zip`（SHA a5a5dace…4e2c、4,629,901bytes/28flat）を `submissions/` とDesktopへ複製し、`submissions/log.md` に記録した。Kaggle側で同じ手順で作り直したZIPがこのbytesと一致し、その展開物だけで対戦した。
- 公式制限：1手の最大 .609秒、生成＋初回 .629秒、RSSの最大 1.08GB（3秒・7.5GiBの内側）。error 0。
- 規則：全7戦で全規則の全行再計算に合格（例外0・境界0）。G2Hの差し替え計1,319行（1戦123〜295行）、S3の突破役の高度保持計1,401行。

| 相手 | 色 | 自軍の得点（診断のみ） | 終わり方 | G2Hの差し替え行 |
|---|---|---:|---|---:|
| H4 | 赤 | .755 | ELIMINATION | 267 |
| H4 | 青 | .850 | ELIMINATION | 158 |
| BenchMark | 赤 | .755 | ELIMINATION | 194 |
| BenchMark | 青 | .775 | ELIMINATION | 123 |
| C0 | 赤 | .800 | ELIMINATION | 157 |
| C0 | 青 | .767 | ELIMINATION | 125 |
| 自己対戦 | 赤 | .133 | ELIMINATION | 295 |

## 提出枠の案（ユーザー判断、投稿はユーザー）
いまの公開2枠は ①L2 ②Q1（12/03 21時の決定）。
- 案A（推奨）：①L2 ②Q1 のまま。G2Hは手元では探索・追試とも superior だが、S3の系統（S3は公開の1秒ごとの相手に2勝14敗）で、手元の速攻型の相手もS3と同じ型なので、公開でS3の弱さが直ったかは手元では分からない。同じ因子をQ1の系統へ載せた L1H 対 Q1（[設計案](../2026-12-04_l1h-design/design.md)）を先に測る。
- 案B：①L2→G2H に替えて、公開でQ1と同じ期間に比べる（30戦で約1日）。手元で最も強い差（速攻型 +.14）が公開の1秒ごとの相手に出るかを直接見られる。S3を外したときと同じ型の負けが続けば、30戦で戻す。
