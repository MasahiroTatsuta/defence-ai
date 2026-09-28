# H4混合GPU疎通Notebookの準備（2026-09-28）

**保存版4回収完了**: 2 epoch・2,018更新・学習14戦＋接続2戦、致命的エラー0、33分3秒。
H4登録/学習データ除外/初期重み一致/更新重みCPUロードを確認。[回収結果・次の作業](complete_result.md)。
今回の疎通は再実行不要。性能改善は未確認、固定Learner-50を維持。以下は準備・エラー修正時の履歴。

**最新追記（保存版3）**: 両陣営の接続試験は完走、H4全1,646行動一致。学習側はLearner環境初期化で停止し更新0。
各プロセスのH4登録呼出を追加したrevision 3を準備。[回収・修正・未確認事項](training_error_result.md)。

**同日追記**: defence-ai6保存版2でBlue環境生成エラーを回収。対戦・学習0。
seed型の互換修正を施したrevision 2を準備した。[回収原因・修正・再実行条件](error_result.md)。以下は初回準備時の記録。

**Learner-50を初期値にして、H4を固定の学習相手に加える疎通Notebookを準備した。軽量検証は通過、実Kaggleの接続・学習は未実行。**
変更前の保存版8回収と方針を62180c4へコミット。固定提出ZIPと元の学習・評価ソースは維持した。

[実行Notebook](../../kaggle_nb/notebooks/gpu_h4_smoke.ipynb) /
[貼付4セル](../../kaggle_nb/notebooks/gpu_h4_smoke_cells.md) /
[実行条件と出力](plan.md)。
新規Notebook（推奨名defence-ai6）、GPU T4・Internet On、Inputはsimulator Dataset・defence-ai保存版30 Output・defence-ai2保存版4 Output。
過去の環境準備Notebookは再実行せず、このNotebookで新しいSave & Run Allを使う。

## 今回の範囲

Learner-50の重みだけを初期値にする。optimizerや経験バッファを含む完全な学習再開ではない。
Learnerのモデル・観測・行動表・報酬と、ワーカー2・バッチ4・更新周期4を維持。
まず実HandyRL環境でH4の全行動を元Policyと照合するCPU接続試験を両陣営1試合ずつ行い、通過後に2 epochのGPU学習へ進む。
CPU接続試験は提出時の3秒制限検査ではない。

最初の6カードをH4/Initial/自己対戦×Learner両陣営とし、接続経路を確実に通す。
以降はH4半分・残りは元のInitial/自己対戦等の選択処理。これは疎通用の割当で、性能比較の固定条件ではない。
長時間学習と対照学習は今回開始しない。疎通回収後に、陣営配分なども揃えた同GPU時間の対照と独立CPU評価を固定する。

## 実装

- H4固定5ファイルをNotebookへ同梱し、manifestでSHAを記録。H4の学習・書換えはしない。
- FrozenH4ModelがHandyRLのModelWrapperを介して元のH4Policyを呼ぶ。状態は機体ごと・試合ごとに新規作成。
  発射後の旋回・経由点到達の状態を他機や次試合と共有しない。
- 元のMatchMakerを継承し、Agent割当だけ変更。配置・性能・護衛周回の生成処理は元のまま。
  赤青を入れ替えても学習中Learnerとコピー方策を別のPolicy名にする。
- 学習モデルの初期ロードをstrict=Trueに固定。接続試験でも厳密ロードし、学習開始時のLearner-0とLearner-50の全テンソル一致を終了後にも照合。
- 固定H4・コピー方策等の観測/行動/hiddenを学習対象から除外する既存設定を維持し、実際に生成した全試合の記録内容を検査。
  H4を勾配学習のforwardへ渡した場合は停止する。
- H4両陣営・Initial・自己対戦の生成、実更新、有限loss/重み、元重みからの変化を確認して初めてpassed_pending_recoveryとする。
  失敗時も設定・ログ・保存済み重みを残し、自動再試行しない。
- NumPy配列を含む対戦カードは、ログ保存時だけPython型に変換。シミュレータへ渡す初期状態は変更しない。

## 入力・時間

2026-09-28のKaggle API確認で、simulator Datasetは保存版1、defence-aiは保存版30、defence-ai2は保存版4だった。
配布wheelとGPUソース46ファイルを保存版30のmanifestで照合。旧Datasetの依存指定は同梱更新版を一時ディレクトリへ適用し、Ray2.46.0を含む既存GPU手順を再利用。
Learner-50はSHA 0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4dに一致するInputだけを使う。
入力欠落・不一致は学習前に停止する。

目安60〜90分、全体3時間。セットアップ45分、接続2試合は各10分。
学習は2 epoch・内部30分、外側45分。2 epoch未達は成功としない。GPU枠は実行時にKaggle画面で確認する。
出力gpu_h4_smoke_<実行ID>/、回収slugは推奨名を使った場合defence-ai6。

## ローカル検証

`PYTHONPATH=/tmp/defence-ai-h4-verify-deps .venv/bin/python experiments/2026-09-28_h4-gpu-smoke/verify_local.py` が成功。
PyYAML6.0.3を検証専用/tmpへ導入した。評価依存・プロジェクトのvenvは変更していない。

- 元のH4本体との120行動一致、機体間・試合間の状態分離、警報/境界/残弾/経由点、乱数不使用を検査。
- 元のsetAgent本体を含む30カードを検査。先頭6カード、赤青交替、コピー方策名の分離を確認。
- 実HandyRL ModelWrapper/Generator本体をスタブ環境で4試合実行し、両陣営のH4行動一致とH4データの学習除外を検査。
  検査に使ったGenerator/ModelWrapper/trainのソースSHAは実GPU保存版30と一致する。
- 非厳密ロード要求も厳密ロードへ変換し、欠落キーを拒否。H4が片陣営にしかない等の未完了検査も拒否。
- 実MatchMakerの護衛初期位置生成でNumPy配列を含むログの保存と入力不変を検査。
- 4セル連結fixtureで実入力の選択・重みSHA・設定生成・期限・CPU/GPU呼出順・失敗保存を検査。
  設定差分を戻すと既存GPU疎通設定と完全一致する。Notebookと貼付セルも一致。

実torch/Ray/ASRCAISim1はローカル起動していない。
Kaggle上の実シミュレータAPIへの接続、H4のFactory登録、実環境での両陣営完走、GPU更新と保存重みはこれから確認する。
今回の疎通成功だけでは強さや提出互換性を判断しない。学習後の未使用seedによるCPU評価、3秒/7.5 GiB/オフライン、初回処理時間の安定性確認が残る。
