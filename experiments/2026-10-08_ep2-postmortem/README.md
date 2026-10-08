# EP2全80対の事後診断

[結果と限界](result.md) / [全80対の対話画面](review.html) / [集計](analysis.json) / [原本SHA](source_verification.json) / [検証](verification.json)。

cf101d0で集計項目と全160試合の範囲を先に固定。analyze.pyは保存されたJSON/gzipを標準ライブラリで読む。verify.pyは全消費SHA、全112変更の観測幾何、全射撃指令の原ゲート/RNorm、20 seed赤青の対応差とSEを別算術で検算する。失敗195・診断24試合は性能解析から除外し、元の正式採否は変えない。

```bash
.venv/bin/python experiments/2026-10-08_ep2-postmortem/analyze.py
.venv/bin/python experiments/2026-10-08_ep2-postmortem/build_review.py
.venv/bin/python experiments/2026-10-08_ep2-postmortem/verify.py
```

新規対戦・推論・学習・POST・性能標本追加0。MacでASRC/Ray/torch/pickleを起動していない。
