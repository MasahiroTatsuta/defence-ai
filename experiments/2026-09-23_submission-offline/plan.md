固定Learner-50の提出候補ZIPと、Internet Offでの8戦検査の再現手順。
**2026-09-24回収完了**: defence-ai5保存版2は8戦エラー0、20分33秒。保存版CPU・Internet Offを照合済み。
行動最大2.539秒、最大RSS0.937 GiB、実ZIP/重み/ソースのhash一致。準備・検査とも再実行は不要。
候補ZIPはKaggleオフライン動作確認済み・未提出。既知依存不整合2件と公式環境確認は残る。
BenchMark3勝1分・H4は4敗。性能追試と合算せず、次の候補は敗戦診断と提出条件の最終整理。H4は保持する。
以下は実行済み構成の再現用。新しい実験を自動開始する手順ではない。

## 1. 完了済みの準備用Notebook（再現手順）

`submission_runtime_prepare.ipynb` を**新しいNotebook（例: defence-ai4）**にインポート。
CPU、Internet **On**。次のInputを追加して **Save & Run All**。

- `masahirotatsuta/asrc-simulator-dist`
- `masahirotatsuta/defence-ai3` 保存版2のOutput（160戦追試）

固定ソースとLearner-50をhash照合してZIPを再生成する。ローカルの候補ZIPと同じSHA256になる。
指定版の実行環境を構築・検査し、`submission_runtime_bundle` に環境アーカイブとZIPを保存する。
保存版2の準備実測は18分24秒、環境アーカイブ約3.34GB。全体3時間上限。
`summary.json` の `status=bundle_ready` を確認して次へ進む。
GPU・GitHub Secret・pushは不要。これはオフライン検査の成功を意味しない。

## 2. 完了済みのオフライン検査（再現手順）

`submission_offline_check.ipynb` を**別の新しいNotebook（例: defence-ai5）**へインポート。
CPU、Internet **Off**。Inputは**masahirotatsuta/defence-ai4 保存版2のOutputだけ**。新規Save & Run All。
Online/Offlineで同じNotebookを使わない（自分のOutputをInputへ接続する構成を避ける）。

Kaggle既存Python 3.10・OS等の指紋一致とアーカイブhashを確認し、保存した環境を/tmpへ復元する。
検査側ではpip install・ネット経由のダウンロードは行わない。
実際のZIPだけから `SubmissionAgent` を展開し、BenchMark/H4×赤青各2、計8戦。
最初の1戦が失敗したら停止する。1戦10分・全体3時間、毎戦保存。保存版2では環境復元を含め全体20分33秒。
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
defence-ai5保存版2でこの併存環境のimport・演算・Internet Off復元・8戦を確認済み。
主催評価イメージそのものとの一致や、公式投稿での完走は別途確認が必要。

提出候補ZIPは追試の11ファイルに、`agent_config.json`と同内容の`config.json`を追加した計12ファイル。
必須4関数、相対import先、モデル構造と重みを同梱し、zip直下に配置する。
重み本体やZIPはGit対象外。生成済みZIPはsubmissionsとDesktopに保存する。
