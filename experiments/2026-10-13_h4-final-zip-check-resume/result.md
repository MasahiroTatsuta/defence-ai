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
