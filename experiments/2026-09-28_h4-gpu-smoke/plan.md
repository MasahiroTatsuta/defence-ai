# Learner-50からH4混合GPU学習へ接続する疎通（2026-09-28）

**修正版 revision 3（2026-09-28）**: defence-ai6保存版3では両陣営接続試験が完走したが、学習側の環境初期化で停止。
各RayプロセスでH4登録処理を環境生成前に呼ぶよう修正し、actorログと登録記録を保存する。軽量回帰検証通過、修正版のKaggle実行は未確認。
revision 2のseed型修正は維持する。
既存defence-ai6へ再インポート（またはコード4セル全置換）し、同じInput・設定で新しいSave & Run Allを使う。
以下の新規作成は初めて実行する場合の手順。

新しいNotebook（推奨名defence-ai6）へgpu_h4_smoke.ipynbをインポート、または貼付4セルを全置換。
GPU T4・Internet On。利用可能なGPU枠はKaggle画面で確認する。実行開始時にもGPUがなければ停止する。

Inputに次の3つを追加する。

- Dataset: masahirotatsuta/asrc-simulator-dist
- defence-ai 保存版30のOutput（検証済みGPU学習ソース）
- defence-ai2 保存版4のOutput（6時間学習のLearner-50）

H4の固定5ファイルはNotebook同梱。defence-ai4/defence-ai5はInputに不要。
過去のGPU/環境準備Notebookの再実行は不要。新しいSave & Run Allで実行する。

## 確認すること

1. 配布wheelと固定ソースをハッシュ照合し、Python 3.10・torch2.7.0・Ray2.46.0で環境を構築。
   Datasetの現行版は保存版1（2026-09-28にAPI確認）。wheelは照合し、旧依存指定は同梱する更新版へ置換する。
   固定ソース照合後、一時コピーのHandyRL環境へseed型の互換修正と環境生成前の登録処理呼出を適用し、修正後SHAも保存する。
2. Learner-50をCPUへ厳密ロードし、実HandyRL環境で学習機がBlue/Redの2試合を完走する。
   相手H4の全行動を元のH4Policyと照合。これは接続の検査であり、提出時の3秒・性能検査ではない。
3. 同じ初期重みで2 epochの短いGPU学習。最初の6カードはH4/Initial/自己対戦を両陣営へ割り当てる。
   以後はH4半分・残りは元の相手選択。疎通用の構成で、長時間性能比較の条件ではない。
4. 学習開始時の保存重みとLearner-50の全テンソル一致、更新後の重み変化・有限loss/重み、H4両陣営と既存相手の試合生成を検査。
   H4側の観測/行動/内部状態を学習対象から除外したことを全生成試合で検査する。

H4は凍結相手で、訓練しない。Learnerのモデル・観測・行動表・報酬を維持する。
初期値として重みを使う。optimizerと経験バッファを含む完全再開ではない。
2ワーカー・バッチ4・更新周期4を維持。回収後に、同GPU時間の対照学習とCPU独立評価を設計する。

## 時間・出力

目安60〜90分、Notebook全体上限3時間。セットアップ45分、接続試合は各10分上限。
学習内部30分・外側45分。30分で2 epochへ届かなければ不完了として保存する。
失敗時のログ・設定・途中重みは残し、自動再試行しない。
GPU用の専用Rayクラスタを使い、終了時に停止する。Intel Macでは実Ray/torch/シミュレータを起動しない。

出力はgpu_h4_smoke_<実行ID>/。成功状態はpassed_pending_recovery。
学習プロセスの登録記録はprocess_initialization/、Rayのactor標準出力/エラーはray_logs/へ保存する。
終了後は「回収してください」（新しいNotebookのslugがdefence-ai6以外なら名前も添える）。

実KaggleのH4接続・GPU学習は未確認。この疎通だけで強さの改善や提出条件の合格とはしない。
提出時はCPU・3秒/7.5 GiB・オフライン。固定提出ZIPは維持し、初回処理時間の安定性は別途検証する。
