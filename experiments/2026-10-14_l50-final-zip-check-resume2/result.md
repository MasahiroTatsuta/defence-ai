# L50 ZIP最終検査のProbe依存修正・再開

旧247は対戦前Probeの不要なpsutil依存で停止、実戦0。ZIP/重み/制限を変更せず、検査器JSON保存だけをstdlibへ修正する。

実Probeのstdlib依存/JSON保存をnative stubで実行する回帰検査を追加、軽量17群合格。実装6935993を固定して248最初1戦→原票合格後249残3戦を開始。監視92816/caffeinate92817稼働。0/4・未提出・性能加算0。

## 最初1戦の回収・独立検査合格、残3戦開始

248 v1はcomplete。109原本の全SHA/保存4セル/image/CPU4/Private/Internet Off/Input版・実ZIP/展開13SHA/4関数/reset/actualPolicyとScope/全原票を別stdlibコードで照合合格。初回0.330732763秒・最大同値、RSS921,141,248 bytes（約0.858GiB）、error0。TIMEUP得点0.5は診断用で性能加算0。249 v1へ残3戦をPOST一度、現在1/4検証・全ZIP最終offline未確定・未提出。

## 全4戦の回収・独立検査完了

**L50提出ZIPの新版オフライン4戦・独立検査完了（2026-10-14）**: 248/249各v1 complete。実ZIPをFinalL50へ展開しBM/H4×赤青4戦・エラー0、全230原本/37,487,669 bytesのSHA、実4セル/固定image/CPU4/Private/Internet Off/Input226 v1＋新版Dataset v1、実4関数/reset/actualPolicy/Scope実呼出し復元を別stdlib監査で照合。初回込み行動最大0.377951547秒、RSS0.857880 GiBで3秒/7.5 GiB内。learner50_20261014_candidate.zipは4,539,323 bytes・SHAe5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994、Desktop同一。固定重み/config/NNは保持、初回短縮2ファイルだけ反映。指定torch2.7.0公開ソースのmask ASTも一致。最新GETで両保存版/4セル/Output一覧/ログ不変。submission_zip_offline_verified・未提出・性能加算0、H4を第一候補/L50を追加比較候補として保持。21:06:31 JST監視完了、92816/92817終了・実行中/待機/回収待ち0、Mac常時稼働不要。旧246/247は対戦前の検査器不備として原本/失敗/lock保持、今回4戦へ加算しない。実投稿サーバーのwheel/受理/順位は未確認。次は投稿開始後にユーザーがH4/L50を提出し受理・相手別原票を確認する。研究用L50中立性/既知TIMEUP診断は別に未実装。以下は以前の履歴。

修正後監視26.49分（queue/環境復元/回収を含む）。前処理で失敗した246/247は実戦0として原本保存し、最終4戦は248/249だけ。全4戦・初回込み制限・ZIP同一性の検査に合格。性能追加0、実投稿なし。

[独立検査と全原票](../2026-10-14_l50-final-zip-recovery/result.md) / [最新GET](../2026-10-14_l50-final-zip-recovery/live/verification.json)。
