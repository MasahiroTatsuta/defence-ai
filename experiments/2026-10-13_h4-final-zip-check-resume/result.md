# H4最終ZIP検査の開始前修正と再開

元の `2026-10-13_h4-final-zip-check` はPOST前の追加確認で停止。
Kaggleの不存在private Notebookへのpullは403で、404を必須とした確認方法がこのAPIでは使えなかった。
自己所有全ページに244/245がないことを複数回確認。元campaignのPOST lock/request/acceptedは存在せず、新対戦0。
旧停止記録を保持し、新しい再開ディレクトリで開始前確認だけを修正する。

従来の成功実験と同じ、全ページ自己所有一覧・既知private226/243の存在と、Inputの直接GET/保存版/image/設定を確認する。
不存在pullの403を不存在の証明と解釈しない。承認回避やPOST再送をする処理ではない。

H4 ZIPのSHA、内容、Desktopコピー、固定4カード、CPU/offline/3秒/7.5 GiBは無変更。
軽量検査後にcommit保存し、244の最初1戦→原票合格後245の残3戦という同じ順序で開始する。
開始前は0/4、実ZIPのオフライン確認未完了・未提出。経過と結果は後で追記。

## 16:45 JST開始確認

変更前be0949f、開始前確認修正d23b641、軽量14群合格。defence-ai244 v1/kernel138456066 running。POST一度・実4セル/固定image/CPU/Private/offline/Input版をGET照合した。監視86325/caffeinate86326稼働。最初1戦の原票検査後だけ残り3戦を245へ開始する。現時点では検証0/4・実ZIP offline未完了・未提出・性能追加0。

## 最初1戦の回収合格、残3戦を開始

244はcomplete。102原本/9,637,418 bytesの全SHA、ZIP/展開5SHA/必須4関数実呼出し/actual FinalH4.H4Policy、CPU4・初回込み3秒/7.5 GiB・全原票を検査し合格。別stdlib監査も同じ結果。H4初回0.001048825秒・最大0.001334723秒、RSS885,776,384 bytes。得点0.73は診断値で性能へ加算しない。

07:53:23 UTCに245 v1/kernel138457073をPOST一度、実4セル/固定image/CPU/Private/offline/Input版をGET照合。残3戦がqueuedで開始。検証1/4・全ZIP offline未確定・未提出。

## 全4戦の回収・独立検査完了

**H4最終ZIPの新版オフライン4戦検査完了（2026-10-13）**: defence-ai244/245各v1 complete。実ZIPをFinalH4へ展開しBM/短縮L50×赤青の4戦・エラー0、全216原本/19,354,683 bytesのSHA、保存4セル/固定image/CPU4/Private/Internet Off/Input226 v1＋新版Dataset v1、必須4関数実呼出し/reset・actual FinalH4.H4Policyの由来を別stdlib監査で照合。初回込み両軍行動最大0.425181313秒（H4自身0.001334723秒）、RSS0.863659 GiBで3秒/7.5 GiB内。実ZIP15,433 bytes・SHA7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5、Desktop一致。08:10:03 UTCの再GETでも両実版/4セル/最新Output一覧/ログが一致。submission_zip_offline_verified、未提出・性能加算0・H4維持。08:08:57 UTC（17:08:57 JST）監視完了、86325/86326終了・実行中/待機/回収待ち0、Mac常時稼働不要。旧POST前403停止は原本保持。次は投稿開始後にこのZIPをユーザーが提出し、研究は別にL50の8初回＋12完走の中立性/既知TIMEUP診断を実装する。投稿サーバーの実wheel/受理/順位は未確認。以下は以前の履歴。

最初102＋残り114原本＝216、19,354,683 bytesを全SHA照合。監視全体23.69分（queue/環境復元/回収を含む）。BM赤0.73勝・青0.8勝、L50赤0.225敗・青0.708487179勝は動作診断値で、4戦を性能の証拠へ追加しない。実投稿なし。

[全4原票の別実装監査](../2026-10-13_h4-final-zip-recovery/result.md) / [最新GET確認](../2026-10-13_h4-final-zip-recovery/live/verification.json)。
