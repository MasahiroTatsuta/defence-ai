# 6時間GPU学習：学習時間延長の試験

GPU2 epoch疎通とCPU8戦完走を確認済み。次は学習時間を6時間へ延長する。
疎通と同じ初期設定（seed 0、初期重みなし）から開始。以前の2 epochの続きの再開ではない。
モデル・観測・報酬・ワーカー2・バッチ4・更新周期4・リプレイ容量は疎通と同じ。
この試験では時間の効果を見て、その後に学習設定を検討する。H4は引き続き比較基準。

1. `defence-ai2` にこのNotebookをインポート、またはコード4セルを全置換。
2. AcceleratorはGPU T4（T4×2でも使用は1基）、InternetはOn。
3. Inputは `masahirotatsuta/asrc-simulator-dist` と `masahirotatsuta/defence-ai` 保存版30 Output。
4. Save & Run All。GitHub Token・push不要。

学習内部の時間目標は6時間。終了判定は更新時なので少し超過する。
学習プロセスの監視上限7時間、Notebook全体8時間、環境構築45分上限。
ユーザーの9時間制限に1時間の余裕を取り、停止時は子孫プロセスも終了する。
Kaggle自体による強制終了・切断まで防げるものではない。

1 epochごとに番号付き重みを保存。最後にCPUで重みの有限値・実更新・学習ログを検査する。
6時間の正常終了、epoch 3以上、生成試合14超、有限loss・重みが揃った場合だけpassedとする。
失敗や時間切れはfailedとして理由と保存済みcheckpoint一覧をsummary.jsonへ記録する。
生成先は `gpu_duration_<日時>_<識別子>/`。成功後にCPUでBenchMark/H4との対戦評価を行う。
GPU学習中の自己対戦スコアを、評価用スコアやH4に対する強さとは扱わない。
