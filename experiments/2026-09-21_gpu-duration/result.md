# 6時間GPU試験の準備記録

## 2026-09-22回収：defence-ai2保存版4、正常終了

`gpu_duration_20260921T141918Z_a9558c` は全体22,628.10秒（6時間17分08秒）で完了。
学習内部22,072秒（6時間07分52秒）。6時間到達後の更新時に正常終了し、8時間監視上限内。
50 epoch、optimizer更新38,126回、生成206試合、記録loss300件すべて有限。
番号付き重み1〜50の全50個とLearner-latestを回収。最終重みは `Learner-50.pth`。
SHA256: `0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d`。
Kaggle上でCPUロード・全テンソル有限値の検査がpassed。torch2.7.0 / Ray2.46.0 / Tesla T4。

原本119ファイル＋Notebook/metadata/logと、analysis.json・recovery.jsonを
`recovered/gpu_duration_20260921T141918Z_a9558c/` に保存。重み本体はGit対象外。
Notebook AST、ソース/wheelのmanifest記録、helper hash、設定の2項目だけの変更、
最終重みSHA256・途中重みの連番、TensorBoard更新数/loss、CSV episode 1〜206を独立照合。
学習用対戦はInitialとの79戦と自己対戦127戦。これを評価用BenchMark/H4への成績と混同しない。
evaluation statsのNan (0)はeval_rate=0による未評価。学習lossのNaNではない。

次は最終重みをCPUで実対戦評価し、短い疎通重み・H4との比較を行う。
今回の回収だけでは強さの改善・採用・提出互換性は判断できず、H4を引き続き基準とする。
新しいCPU評価セルは今回の回収では作成していない。

以下は準備時の記録。

2026-09-21作成。実GPU長時間実行は未実施。変更前の状態は `1f20b5c` に保存済み。
Notebookは約13KBで、Kaggleのソース1MB制限を下回る。Git管理対象のnotebooks配下に生成する。
GPU保存版30のOutputから検証済み46ファイルを取得し、固定manifest全体のSHA256と各ファイルを照合。
今回追加するprepare_training/verify_durationだけを可読コードとして同梱する。
前回のCPU版で不足したH4やgit cloneされたリポジトリを参照する処理はない。

設定はGPU疎通からepochs 2→-1、time_limit 1800→21600だけ変更（保存先を除く）。
初期重みなしで開始。optimizer・経験バッファを含む再開ではなく、学習時間の効果を見る試験。
モデル、報酬、2ワーカー、バッチ4、更新周期4、保存周期1、replay最大64 episode/20,000容量を維持。
この小さな設定の最適性は未確認で、6時間で強くなると保証するものではない。

学習内部6時間、外部監視7時間、全体8時間。学習停止後の検査に5分を予約。
内部の時間判定は更新時なので6時間を少し超える。正常終了マーカーと経過時間を検査し、
3 epoch以上・14試合超・実更新・有限loss/重みが揃うことを確認する。
番号付きcheckpointは毎更新で保存し、異常時には一覧と理由をsummaryへ残す。failedをpassedへ変更しない。

ローカル検証：保存版30ソースを復元した入力fixture（symlink別名含む）で4セルを実行。
インストール・GPU・学習は置換し、実際の設定生成と2項目以外の不変を確認。
8時間の期限、学習監視上限、GPUを隠した保存検査、途中失敗時のcheckpoint一覧保存を確認。
入力なし・ソース破損、未完了ログ、6時間未満、epoch不足、試合数不足を拒否した。
実GPUは起動していない。成功後にCPU版でBenchMark/H4に対する性能を確認する。
