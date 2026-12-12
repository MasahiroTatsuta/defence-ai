# LCR 実ZIP7 の結果：`actual_ZIP7_passed`

12/12 22:03 JST に全2job・7戦の全回収と Host 独立検査が完了（`all_cases_completion.json`、再試行0）。`python3 -B analyze.py` → `analysis.json`。合否は [design.md](design.md) 2章（初回POST前に固定）。

- 提出用ZIP `learnerr0_lcr_v120_20261212_candidate.zip`（SHA 14f6caec…e49d、4,697,143bytes/35flat）を Kaggle 側で同じ手順で作り直し、SHA 一致を確かめてから、その展開物だけで対戦した（`actual_ZIP_binding.json`）。自己対戦の相手も同じ展開物の複製。
- 7戦とも error 0。1手の最大 0.654秒、生成＋初回 0.681秒、最大RSS 1.10GB（3秒・7.5GiB の内側）。
- 規則の全行再計算（LCR追試と同じ `verify.rule_checks`：D2・W1・W2・Q1・守り役・E2・PD・RC・HG・HR・EVF）に7戦とも合格。役の不一致・K超過介入は0。
- E2 1,068行・EVF 870行（早い回避 46）・PD 77行・RC 146行が働いた。HG の引き金は7戦とも働かず（相手は速攻型ではない）、HR も0行。**この7戦では LCR は LC と同じ動き**をした（HG・HR は引き金が無いと働かない）。

| 相手 | 色 | 得点（診断） | 終わり方 |
|---|---|---:|---|
| H4 | 赤 | .833 | 全機撃墜 |
| H4 | 青 | .820 | 全機撃墜 |
| BenchMark | 赤 | .786 | 全機撃墜 |
| BenchMark | 青 | .750 | 全機撃墜 |
| C0 | 赤 | .767 | 全機撃墜 |
| C0 | 青 | **.214** | 全機撃墜（負け） |
| 自己対戦 | 赤 | .867 | 全機撃墜 |

- C0 青の1戦は負けた。HG・HR が働いていないので LC と同じ動きであり、LC実ZIP7（別 seed）では C0 青 .871 で勝っている。seed の違いによる1戦の結果で、合否・強さの根拠にはしない（得点は診断のみ）。

## 次
- `python3 -B export.py` 済み：`submissions/learnerr0_lcr_v120_20261212_experimental.zip` と Desktop（SHA 14f6caec…）、`submissions/log.md` に記録。競技への投稿はしていない。
- 最終の判定は `noninferior`（探索 M +.0139・追試 M +.0133）。速攻型への勝ちは 62→86勝/160 と大きく増えたが、BMR・B26 で小さく負けが増えた。提出を LC から替えるかは、公開比較（例：①LC ②LCR、または ①L2 ②LCR）を見てユーザーと決める。
