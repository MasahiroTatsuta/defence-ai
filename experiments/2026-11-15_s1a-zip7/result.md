# S1a 実ZIP7 結果（2026-11-15）

## 結論

**合格。** 提出用ZIP `learnerr0_s1a_v120_20261115_experimental.zip`（4,551,655 bytes、16 flat、SHA `b54bfbec6a562176768a6f1d6ef79d99e62396101415c2fd66a68fb077b72943`）は、v1.2.0・Kaggle CPU・オフラインで7戦すべて完走し、3秒/7.5GiB内。`submissions/` とDesktopへ複製済み。最終提出の選択はまだR0（公開枠での同時比較が残る）。

## 実行

- 2job（defence-ai755：1戦 → 全回収・検査合格後 defence-ai756相当の2job目：6戦）。全回収・Host独立検査合格、error0・再POST0・失敗job0、GPU0。
- 両jobでKaggle側が作ったZIPのSHA・サイズ・16 memberがHostのZIPと一致し、展開物だけをAgentとして使ったことを結合票で確認。

| 条件 | seed | 自軍得点（診断） | 終局 | 最大行動秒 | 生成＋初回秒 | 最大RSS |
|---|---|---|---|---|---|---|
| H4 赤 | 28086001 | .812 | ELIMINATION | .376 | .396 | 0.97GiB |
| H4 青 | 28086002 | .900 | ELIMINATION | .385 | .406 | 0.96GiB |
| BenchMark 赤 | 28086003 | .850 | ELIMINATION | .420 | .440 | 0.98GiB |
| BenchMark 青 | 28086004 | .850 | ELIMINATION | .435 | .456 | 0.95GiB |
| C0 赤 | 28086005 | .755 | ELIMINATION | .647 | .666 | 1.00GiB |
| C0 青 | 28086006 | .767 | ELIMINATION | .651 | .670 | 0.99GiB |
| 自己対戦 赤 | 28086007 | .775 | ELIMINATION | .657 | .676 | 0.99GiB |

- S1検査は全7戦合格（役の不一致0、K超過0、turnのみ差替え、自機MWS時はNN回避、NN行動の厳密再生）。H4/BenchMark/C0/自己対戦の4種はS1で初めて走らせたが問題なし。
- 得点は各1戦の診断で、性能の証拠ではない（7戦全勝だが性能標本へ加算しない）。

## 次

公開枠でR0と同時期に比較（投稿はユーザー）。比べ方と最終チェック2枠の推奨は `docs/HANDOFF.md` の最上段。
