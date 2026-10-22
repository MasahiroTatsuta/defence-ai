# 固定R0の最終提出ZIP CPU・オフライン検証（2026-10-22）

固定R0 e30/update13855は主400＋追加440の性能基準を通過済み。今回は実際の最終ZIPを対象とする互換性7戦で、性能試合への加算・学習・正式採用/公開選択変更・投稿は行わない。変更前コミット6bea785a。最終候補は`submissions/learnerr0_e30_20261022_candidate.zip`、Desktopにも同名・同一bytesをコピーした。13flat/4,538,975 bytes、ZIP SHA256 `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`。旧実験ZIPと同じSHA、Agent/重み/設定は変更していない。

予約済みseed26110190でH4・固定C0・BM各赤青6戦＋同型戦1戦。最初のH4赤1戦を全API回収・検査してから残6戦へ進む。通常1本ずつ、300秒実ログ無応答時の同条件再POSTは旧版も保持して最大2本/全体5枠以内。全試行を回収し、最初にPOSTした監査合格を原票に固定する。

KaggleCPU4/private/InternetOff・指定イメージ/配布v1.1.0・Python3.10/指定依存、Input226v1の環境と294v1の固定R0を使う。Kaggle上でローカルZIPと同一bytesを再現し、同一SHAを検査してからFinalAgent/MirrorAgentへ実展開する。必須4関数/actual Policy/reset/冷開始、315有限CPU tensor/NN hidden512/logits37/mask復元を確認。初回モデル読込み・観測フック・factory費用を含む応答3秒未満、RSS7.5GiB、外側1800秒/Notebook4hを保持する。元研究期限2026-10-23T00:11:26.844659+00:00も延長しない。指定外のnumpy/typing依存metadata不整合2件は旧固定環境から継承し、環境確認票に明示する。

既保持原本・既存ZIP2,567,797,218 bytesに新ZIP、2job各256MiB全原票、再試行256MiBを含む全件予約は3,377,642,561 bytes（3.1457GiB）/5GiB。空き10GiB＋回収2GiBを各POST前に確認する。記録上限で失敗した場合は原本とlockを保持し、全体上限/科学条件/公式制限を変えず原因修正と同条件再実行を行う。

実ZIPの再現/展開、4セル・helper/固定7カード、初回回収ゲート、POST前CPU/offline/Input/資源検査、容量・失敗途中加算拒否・POST順固定、公式時計factory加算、NN/3秒/RSS検査をstdlib/AST/mock8件で確認した。ローカルでモデル/Ray/nativeは起動していない。これらの軽量成功を実環境の完走とは扱わない。

監視はcontroller30秒・GET60秒・保存SSE再接続45秒、共有API間隔1.2秒/Retry-After、300秒実ログ無応答検出。API runningで進捗時刻を戻さず、監視再開は旧last_eventを引き継ぐ。最新状態は[state.json](state.json)と各runs/watch_state.json・job01/recovery_report.json。全回収後にfinish.pyで全原本/保存版/実ZIP・Desktop/各制限/監視終了を再検算してcompletion.jsonを作る。完了票までは最終ZIP確認済みとしない。

**実行中（2026-10-22 10:36 JST）**: 401 v1へ先行H4赤1戦をPOST。実4セル/CPU/private/InternetOff/固定image/Input226・294v1をGET照合し、OUT01:35:56 UTCで実ZIP再現・展開後の環境復元開始を確認。controller/60秒GET/SSE/300秒検出/caffeinateが継続、回収0/7。残6は先行全API回収ゲート後だけ解放する。
