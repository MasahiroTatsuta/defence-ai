# 項目別報酬分析とR0/R1実装

2026-10-19。変更前コミット `1e3e3b0d`。D0成功8戦の保存原票を読み、報酬の内訳と観測系列の割引和を分析する。生の回収物、既存Agent、提出ZIP、重みを変更しない。

R0は現行の `sum(advantages.values())`、R1は方策へ渡すreturn側advantageだけ除外する。両Critic・優先replay・報酬callbackは維持する。GPU270で実行されたtrain.pyをハッシュ固定して、別ディレクトリへのパッチを実装する。固定batchの損失・勾配・優先度検査はKaggle向けに準備し、ローカルではstdlibによる検査だけを行う。

本作業は分析・実装・設計確認。Kaggleへの起動・学習・対戦性能測定・投稿は含めない。公平比較の事前境界は [既定の設計](../2026-10-19_seminar-gap-review/design.md) を維持する。実装前のこのファイルをコミットし、その後に変更する。

結果は [result.md](result.md)、公平条件と未確認事項は [design_review.md](design_review.md)、固定値は [implementation_spec.json](implementation_spec.json)。

ローカル検査（stdlib/stubのみ）：

```bash
python3 -B experiments/2026-10-19_reward-r1/test_reward_r1.py
```

実行物の生成（学習/モデルロードなし、出力先は新規dirを指定）：

```bash
python3 -B experiments/2026-10-19_reward-r1/prepare.py \
  --out /tmp/reward_r1_payload --runtime-root /kaggle/working/reward_r1
```

生成manifestは全ファイルSHAを持つ。repo/C0/model.pthも含むためGitへ追加しない。GPU環境は元GPU270と同じ指定のASRC/Python3.10/torch2.7.0/Ray2.46.0で別途構築する。live quota/image/Inputの確認と新Notebookの保存版/全出力監査の接続は未完了。

接続後に**Kaggle専用**で行う疎通コマンド（今回未実行）：

```bash
/tmp/venv310/bin/python -B /kaggle/working/reward_r1/run_smoke.py \
  --root /kaggle/working/reward_r1
```

R0→R1各4戦/32更新、実CUDA故障注入と固定batch検査を行い、mainは起動しない。成功しても保存版の全出力回収・独立監査までは次段階を解除しない。失敗時はlock/ログ/batch/故障束を保持し、同じ場所へ再実行しない。新しい実行dirへの再bindingが必要。

CPU集計器は正規化済みJSON原票listを入力にする。API監査との接続は設計確認に残しており、このコマンドだけでは実比較の合格を保証しない。

```bash
python3 -B experiments/2026-10-19_reward-r1/compare_scores.py \
  --rows /tmp/verified_rows.json --stage exploration --phase primary \
  --out /tmp/r1_primary_result.json
```
