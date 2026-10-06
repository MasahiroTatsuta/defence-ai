# EP1初回の失敗出力回収

[defence-ai124 保存版1](https://www.kaggle.com/code/masahirotatsuta/defence-ai124) はNotebook検査器エラー。最初の通常A_referenceは実対戦を完走したが、EP1_readonlyと全後段は未実行。原本・error・failed・POST lock・元実行コードを保持したまま、回収専用の標準ライブラリ解析で完走原票を独立検査する。

[回収結果](result.md) / [検査結果](verification.json) / [乱数の証拠](rng_analysis.json) / [識別子の証拠](reference_analysis.json) / [次の修正条件](next_steps.md)。

```bash
.venv/bin/python experiments/2026-10-06_ep1-recovery/analyze.py
```

このコマンドは保存した出力を読むだけで、Kaggle POST、ASRC、Ray、torch、pickle読込みを実行しない。元の成功専用検査器がerrorを拒否することも確認する。別検査の成功を元Notebook成功・診断対合格・性能標本に置き換えない。
