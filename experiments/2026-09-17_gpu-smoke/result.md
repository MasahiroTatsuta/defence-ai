# GPU疎通セルの準備記録

実GPU・Ray・シミュレータを使った学習は未実行。
2026-09-18に相手変更のCPU確認を回収し、次回の実行対象をこのGPU疎通へ進めた。
コードと疎通設定は準備時の検証済み内容を維持し、実行順序の説明だけを更新した。
変更前は0bf0ea0。既存の学習コード・設定・依存指定の原本は変更していない。

Kaggle Datasetのrequirements.txtを認証APIから読んだ結果、Rayの固定が含まれていなかった。
保存版27のfreezeにもray==2.58.0が残っていた。Notebookはwheel9個のSHA256が一致することを確認し、
更新版requirements（Ray2.46.0）を一時領域に組み合わせて使う。Dataset本体への外部書込みは不要。
更新版の周回速度・方向処理を含む学習コード、Python版Agent/Reward、CPU要求修正を同梱した。

ローカル検証：

- 同梱45ファイルのハッシュ、全Pythonソースと4セルの構文を確認。
- 学習設定の原本不変、2 epoch・GPU1・2 worker・1 batcher・CPU予約2.25コアを確認。
- セル2〜4はインストール/GPU/学習部分をfixtureへ置き換えて実行し、パス・保存・失敗処理を確認。
- 実際に別process groupへ分離した孫プロセスも、監視期限で終了することを確認。
- checkpoint判定のルールはtorch/イベント読込みをスタブして検査。更新0・NaN・ログ内例外を拒否。
- 実CUDA演算・ASRCAISim1での周回条件・Rayでの学習・本物のtorch checkpoint読込みはKaggleで確認する。

```sh
PYTHONPATH=/tmp/defence_h4_testdeps_20260915 .venv/bin/python experiments/2026-09-17_gpu-smoke/verify_local.py
```

古い重みは引き継がず、H4を学習済みモデルへ置換するものでもない。
短い疎通の成功を、強さの改善や提出条件での動作保証と解釈しない。
