# 準備・検証状況

2026-09-22作成。実CPU対戦は未実行。

- Notebook: `kaggle_nb/notebooks/cpu_duration_eval.ipynb`、365,392 bytes（1MB未満）。
- 貼付版: 同ディレクトリ `cpu_duration_eval_cells.md`。4セル。
- 評価ソースは保存版2で8戦完走したpayloadのツリーハッシュを照合して再利用。
- 方策変更は重みファイル名をmodel.pthにするだけ。モデル構造、行動、H4、評価制約は維持。
- 長時間側は保存版4の最終Learner-50、短時間側は保存版30のLearner-2を固定ハッシュで選択。
- ソースを同梱してcloneやH4参照欠落を回避。Inputは2つの重みとsimulator Dataset。

ローカルfixture検証に通過。実回収重み、Input別名/循環リンク、重み欠落・破損拒否、
4セルの接続、CPU版torchのインストール指定、両モデルの環境確認呼出し、
実回収結果を使った80戦均等集計、時間予算不足、途中例外での結果保持、TimeOut拒否を検査。
80戦fixtureは過去結果の複製であり、新しいシミュレーション結果ではない。
ローカルでtorch/ASRCAISim1/Rayを起動していない。実推論と実対戦はKaggleで確認する。

再生成・検査:

```bash
.venv/bin/python experiments/2026-09-22_cpu-duration/build_notebook.py
PYTHONPATH=/tmp/defence_cpu_duration_testdeps_20260922 .venv/bin/python experiments/2026-09-22_cpu-duration/verify_local.py
```

テスト用psutil 7.0.0を上記/tmpへ--no-depsで導入。プロジェクト・Kaggle依存は変更していない。
生成には既存のCPU回収payload・NotebookとGPUのcheckpoint_check.jsonが必要。
