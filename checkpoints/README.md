# checkpoints/

**学習済みモデル（重みファイル）の置き場所**。`.gitignore` でモデル本体
（`*.pt`, `*.pth`, `*.h5`, `*.ckpt`, `*.onnx` 等）は追跡対象外にしてある
（このREADMEだけはgit管理する）。

## なぜgit管理しないか

- 学習済みモデルは数十MB〜になりがちで、Gitの差分管理に向かない。
- 評価環境の提出ファイルサイズ上限（64MB）を踏まえると、そもそも巨大なモデルは
  提出できないため、無闇にコミット履歴を太らせる意味がない。
- 再現性は `experiments/` 側のconfig・ハイパラ記録と、Kaggle Notebooks/Colabの
  実行環境（バージョン管理された学習コード）で担保する方針とする。

## 命名規則

`experiments/` の実験ディレクトリ名と対応させる。

```
checkpoints/
└── 2026-09-10_reward-shaping-v1/
    └── model_final.pt
```

## 運用ルール

- 提出候補になり得るモデルは、Kaggle Notebooks/Colab側の永続化（Kaggle Datasets化、
  Google Driveへの保存等）でも必ずバックアップを取る。ローカルの `checkpoints/` は
  あくまで動作確認・提出物作成用の作業コピーとして扱い、ここだけを正とはしない。
- どの実験のどの設定から生まれたモデルかを `experiments/<対応する実験>/result.md`
  に必ず記載する。
