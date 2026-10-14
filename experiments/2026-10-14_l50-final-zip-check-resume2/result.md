# L50 ZIP最終検査のProbe依存修正・再開

旧247は対戦前Probeの不要なpsutil依存で停止、実戦0。ZIP/重み/制限を変更せず、検査器JSON保存だけをstdlibへ修正する。

実Probeのstdlib依存/JSON保存をnative stubで実行する回帰検査を追加、軽量17群合格。実装6935993を固定して248最初1戦→原票合格後249残3戦を開始。監視92816/caffeinate92817稼働。0/4・未提出・性能加算0。

## 最初1戦の回収・独立検査合格、残3戦開始

248 v1はcomplete。109原本の全SHA/保存4セル/image/CPU4/Private/Internet Off/Input版・実ZIP/展開13SHA/4関数/reset/actualPolicyとScope/全原票を別stdlibコードで照合合格。初回0.330732763秒・最大同値、RSS921,141,248 bytes（約0.858GiB）、error0。TIMEUP得点0.5は診断用で性能加算0。249 v1へ残3戦をPOST一度、現在1/4検証・全ZIP最終offline未確定・未提出。
