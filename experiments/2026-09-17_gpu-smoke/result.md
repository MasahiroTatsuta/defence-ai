# GPU疎通セルの準備記録

## 2026-09-18: 保存版30で実GPU疎通に成功

`gpu_smoke_20260918T022512Z_4862d4` を回収。全体2,233.80秒（37分14秒）。
T4・Python3.10・torch2.7.0・Ray2.46.0で2 epoch完了、optimizer更新2,533回、生成14試合。
12件の学習lossは全て有限。保存重みのCPU読込みも成功。
`Learner-2.pth` のSHA256は `ca7d92841fd191cfd13ccd95f9e80c7dc6ef3931f70f1fae3b5d1ab283fd62e4`。
原本は `recovered/gpu_smoke_20260918T022512Z_4862d4/`。重みはGit対象外、Kaggle保存版30にも残る。
Notebook AST、同梱ソース・wheelハッシュ、重みハッシュを照合し、TensorBoard更新数・lossとCSV14行を再集計。
`evaluation stats = Nan (0)` はeval_rate=0による未評価であり、学習lossのNaNではない。

入力探索ではlinux・linux_aarch64・macosの3候補を記録。Linux版だけが9 wheel全て一致した。
今回の入力構成で旧len(options)==1が失敗する理由は複数OS版の混在であり、Dataset欠落ではない。
次はCPU上で評価用エージェントを起動し両陣営の対戦を確認する。強さ・提出互換性はまだ未確認。

以下は準備時の履歴。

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

## 2026-09-18: セル2の入力探索失敗を修正

保存版29のユーザーログではlen(options)==1のassertで停止。学習開始前の環境準備段階。
このassertは0件と複数件を区別できず、原因を示さない不適切な検査だった。
Kaggleのmetadataではasrc-simulator-distの接続を確認し、Dataset APIではLinux wheelの存在を確認。
ただし実行時のoptions内容は旧ログに出ていないので、未検出/重複のどちらかまでは断定しない。

修正前をbe7e137に保存。ディレクトリリンクを辿る探索、同一実体の重複/循環防止、
Linux版9ファイルの全hash一致による選択へ変更。異OS版は拒否し、同一内容の複数コピーは許容。
候補一覧・不足・不一致・選択結果をdistribution_scan.jsonへ保存する。同梱ソースは46ファイル。
8ケース（単一、リンクのみ、別名、循環、同一コピー複数、異OS混在、未検出、不足/不一致を含む）の
回帰テストを実行。セル2〜4全体もリンク経由の入力でfixture検証を通した。
Kaggleでの修正版実行は未確認。既存Notebookではセル2のみ差替え、Save & Run Allで再実行する。
