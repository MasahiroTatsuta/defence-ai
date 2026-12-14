# LCD 実ZIP7 結果（2026-12-15 04:20 JST 完了）

**`actual_ZIP7_passed`**：提出用ZIP `learnerr0_lcd_v120_20261213_candidate.zip`（SHA 331fbedb…、4,699,920bytes/35flat）の展開物だけで7戦。全API原票を回収し Host で独立検査（規則の全行再計算・NNの行動の再生を含む）。

- 7戦 error 0。1手の最大 1.033秒（自己対戦）、生成＋初回 1.057秒、最大RSS 1.13GB（制限 3秒・7.5GiB）。
- HG・HR は1戦（BenchMark Blue）で働いた（HG の行 383、HR の高度保持 92行・上昇の遅れ 17行）。ほかの6戦は相手に速攻型がいない組で、LC と同じ動き。得点は診断のみで合否に使わない。
- 書き出し：`submissions/learnerr0_lcd_v120_20261213_experimental.zip` と Desktop（SHA 331fbedb… 一致、`export.json`）。競技への投稿はしていない（投稿はユーザー）。
- 写したときの残り（判定には関係しない）：`export.py` が `submissions/log.md` に書いた行が LCR の数字のままだったので手で直した。`analysis.json` の `next` の文（公開枠 L2・LC、最終 noninferior）も LCR 時代の文で、実際は最終 `superior`・公開枠 ①LCR ②SPR。凍結済みのコードは変えていない。

| 試合 | seed | 相手 | 色 | 得点 | 終わり方 | 1手最大(秒) | RSS(GB) | HG | HR保持/遅れ |
|---|---|---|---|---|---|---|---|---|---|
| Z0_H4_Red | 28386001 | H4 | Red | 0.829 | ELIMINATION | 0.617 | 1.03 | − | 0/0 |
| Z1_H4_Blue | 28386002 | H4 | Blue | 0.254 | ELIMINATION | 0.675 | 1.07 | − | 0/0 |
| Z2_BenchMark_Red | 28386003 | BenchMark | Red | 0.867 | ELIMINATION | 0.671 | 1.06 | − | 0/0 |
| Z3_BenchMark_Blue | 28386004 | BenchMark | Blue | 0.750 | ELIMINATION | 0.695 | 1.08 | 働いた | 92/17 |
| Z4_C0_Red | 28386005 | C0 | Red | 0.850 | ELIMINATION | 0.726 | 1.10 | − | 0/0 |
| Z5_C0_Blue | 28386006 | C0 | Blue | 0.800 | ELIMINATION | 0.691 | 1.09 | − | 0/0 |
| Z6_self_Red | 28386007 | self | Red | 0.191 | ELIMINATION | 1.033 | 1.13 | − | 0/0 |

途中の出来事：[incidents](incidents.md)（2つ目の job の最初の投稿 ldz2 が「5件上限」で拒否され、300秒の規則で ldz3 を出し直して 12/14 19:32 に検査合格。controller が拒否された ldz2 を見張り続けて約9時間完了を書けなかった）。
