# 実H4 ZIPの新版オフライン4戦検査

元の実装be0949fはPOST前の不存在確認で停止した。存在しないprivate Notebookのpullが403を返すため、
追加したdirect GETチェックを外し、全ページの自己所有一覧・既知private226/243・Inputの直接GETを確認する方式で再開する。
元ディレクトリの停止・失敗記録を保持。POST lock/request/acceptedはなく、244/245は未作成のまま。
この再開も同じZIP・4カード・Input・制限を使い、性能・ZIP自体を変更しない。

事前計画1bbebd5。H4 ZIPは確定版5ファイルからの再作成であり、方策を変更しない。
ZIP SHA7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5、15,433 bytes。
Notebookへ同じZIPのバイト列を固定して持ち込み、入力復元後もSHA/flat/全内部SHAを検査する。

固定Input226 v1＋新版Dataset v1、固定image、CPU4、Private/Internet Off、Python3.10、
初回込み3秒/7.5 GiB、warmupなし。args/config/Agent/native/重みは無変更。
展開package FinalH4だけをmyagentとして使い、実Policyのmodule_file/class/SHAを原票metricsへ記録する。
4関数は別processで呼出し検査し、実対戦は毎回別のcold processで実行する。

1. defence-ai244 v1：seed26101301、H4 FinalH4対BenchMark Redの1戦。
2. 最初1戦の全原票・保存版・実ZIPの検査合格後だけdefence-ai245 v1へ進む。
   同seedのBenchMark Blue、固定短縮L50 Red/Blueの計3戦。

両相手/両陣営、実ZIP/内部SHA、実4関数、初回込み制限、全原票と得点・Hitイベント診断、
保存版ID/1・4セル/image/Input版/CPU/Private/offlineを確認する。L50は検査用相手だけで、H4 ZIPへ混ぜない。
勝敗・平均スコアは動作の合格条件にしない。性能への標本追加0、実投稿/自動採用なし。

新slugの不存在とInputの準備をPOST直前GETで照合する。各slugはPOST一度だけ、受理不明は再送しない。
異常・制限超過・原票欠損・不一致で新規開始を止め、既に実行中の出力をGET回収する。
監視4時間、各Notebook4時間。原本・失敗・lockは保持し、何度も実行して成功を選別しない。

この検査は配布新版を固定したKaggle CPUでの確認。投稿サーバーの実wheelや実受理の保証とは別。
全4原票合格後にsubmission_zip_offline_verifiedを確定し、submissions/log.mdとDesktop SHAを更新確認する。
