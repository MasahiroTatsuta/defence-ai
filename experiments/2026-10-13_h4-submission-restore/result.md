# H4提出ZIPの再作成

ユーザーの削除してしまったH4提出ZIPを作り直す依頼に対応。
確定版 `2026-09-15_h4-confirmation/recovered/h4_confirm_20260915T051504Z_c189c9/B_h4/` の5ファイルを無変更で梱包した。
新版CPU疎通・300戦評価の `payload/eval/H4/` と各ファイルの内容・SHAが完全一致することを確認。

- ZIP: `submissions/h4_20261013_candidate.zip`
- Desktopコピー: `~/Desktop/h4_20261013_candidate.zip`
- サイズ: **15,433 bytes**
- ZIP SHA256: `7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5`
- ZIP直下の5ファイル: `__init__.py`、`agent.py`、`baseline_policy.py`、`args.json`、`config.json`

全内部SHA、CRC、flat構造、Python構文、JSON、必須4関数の静的なexportを確認。
Desktopコピーも同一SHA。ローカルnative・モデル読込みは行っていない。

**生成・静的検査済み、未提出。最終ZIPを展開した新版Kaggleオフライン対戦は未実施。**
既存の新版300戦はH4方策の確認であり、このZIPの最終動作検査の代わりにしない。
提出ZIPはGit対象外、検査内容と内部SHAは `verification.json` に保存。

## 2026-10-13追記：最終ZIPの新版オフライン検査に合格

上記と同じZIP（全bytes無変更）を244/245各v1で展開し、BM/短縮L50赤青の4戦を完走、エラー0。全原票・4関数/actual Policy/CPU4・初回込み3秒/7.5 GiB・保存版/Internet Off・ZIP/Desktop全SHAを独立再検査。**新版Kaggleオフライン確認済み・未提出**へ更新。
[最終ZIPの全回収・独立検査](../2026-10-13_h4-final-zip-recovery/result.md)。
