固定Learner-50の提出候補ZIPと、Internet Offでの8戦検査を準備する。
**SIGNATEへはまだ提出しない。ZIPは未検証の候補**。H4は比較基準として保持する。

## 1. まず実行する準備用Notebook

`submission_runtime_prepare.ipynb` を**新しいNotebook（例: defence-ai4）**にインポート。
CPU、Internet **On**。次のInputを追加して **Save & Run All**。

- `masahirotatsuta/asrc-simulator-dist`
- `masahirotatsuta/defence-ai3` 保存版2のOutput（160戦追試）

固定ソースとLearner-50をhash照合してZIPを再生成する。ローカルの候補ZIPと同じSHA256になる。
指定版の実行環境を構築・検査し、`submission_runtime_bundle` に環境アーカイブとZIPを保存する。
準備は30〜60分程度を見込むが未実測。全体3時間上限。環境アーカイブは数GBになる可能性がある。
`summary.json` の `status=bundle_ready` を確認して次へ進む。
GPU・GitHub Secret・pushは不要。これはオフライン検査の成功を意味しない。

## 2. 準備版が完了した後のオフライン検査

`submission_offline_check.ipynb` を**別の新しいNotebook（例: defence-ai5）**へインポート。
CPU、Internet **Off**。Inputは**準備用Notebookの完了Outputだけ**。新規Save & Run All。
Online/Offlineで同じNotebookを使わない（自分のOutputをInputへ接続する構成を避ける）。

Kaggle既存Python 3.10・OS等の指紋一致とアーカイブhashを確認し、保存した環境を/tmpへ復元する。
検査側ではpip install・ネット経由のダウンロードは行わない。
実際のZIPだけから `SubmissionAgent` を展開し、BenchMark/H4×赤青各2、計8戦。
最初の1戦が失敗したら停止する。1戦10分・全体3時間、毎戦保存。8戦は約20〜40分が目安だが未実測。
行動3秒、最大RSS7.5 GiB、CPU affinity最大4、ZIP 64MB未満を検査する。
検査中のソース・重み改変やランダム重みへの代替は許容しない。

8戦完走時の状態は `passed_pending_metadata_verification`。
回収時に保存版metadataのInternet **Off**・CPU、ZIP/重み/コードのhash、全結果を再照合して確定する。
接続先2つへの到達失敗だけでオフライン確認済みとは扱わない。

## 指定ライブラリと残る制約

TensorFlow 2.13.0、torch 2.7.0+cpu、pandas 2.1.4、scikit-learn 1.6.1、lightgbm 4.5.0、
timeout-decorator 0.5.0、opencv-python-headless 4.11.0.86、Python 3.10を検査する。
Agent・重み・numpy 1.26.4・Ray 2.46.0は追試から維持する。

指定版のTensorFlowとtorchはtyping-extensionsの依存条件が矛盾する。
またTensorFlowのnumpy上限1.24.3と、追試で使用した1.26.4も一致しない。
typing-extensions 4.15.0/protobuf 4.25.8を固定し、**この2件だけのpip check不整合を明記**する。
それ以外の不整合は停止。全指定版のimportとTensorFlow/torchの簡単な演算を実行する。
この併存環境はKaggleで未検証であり、準備セルが失敗したら回収して原因を確認する。
主催評価イメージそのものとの一致や、公式投稿での完走は別途確認が必要。

提出候補ZIPは追試の11ファイルに、`agent_config.json`と同内容の`config.json`を追加した計12ファイル。
必須4関数、相対import先、モデル構造と重みを同梱し、zip直下に配置する。
重み本体やZIPはGit対象外。生成済みZIPはsubmissionsとDesktopに保存する。
