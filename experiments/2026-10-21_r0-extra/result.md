# 固定R0：追加440戦の接続と初回2戦（2026-10-21）

## 358 v1失敗原票の回収（修正再実行前）

358はC0だけ完走後、R0の記録途中で`compressed match output lease exhausted`。全98原本4,194,502 bytesを回収し、保存実4セル・CPU/offline/image/Input・42helper・環境・全SHAを再照合した。完了ペア0・受理性能標本0とし、部分C0は再利用しない。1seedを元にしたログ容量予約と安全余白の割当が小さく、Agentの行動timeout/メモリ超過ではない。失敗原本とPOST lockは保持し、全体5GiB内で初回ログ予約を増やして2戦とも同条件再実行する。[失敗監査](failure_audit.json)。ローカルのattention待機だけを停止し、358は既に終端・全回収済み、旧監視/SSE/無応答検出も終了した。

## 初回起動時の履歴

`defence-ai358 v1`（kernel140012292）へ初回2戦を1回POST受理。保存実4セル・CPU/Private/offline・固定image/InputをGET照合した。OUTのrun名は`r0_extra_extra_001_20261021T113348Z_c503b3`で、11:33:48 UTCのNotebook処理開始と環境復元の進捗を保存版SSEで確認した。対戦開始・完走・全回収はまだ認定せず、同セッションで監視を継続する。SSE read timeoutは接続再試行の状態で対戦timeoutではない。DownloadsのR0/R1原票2件は前回SHA不変、固定標本への加算0。

[主400戦の独立完了票](../2026-10-21_r0-primary/completion.json)と全35受理原票・主ゲートを固定SHAで継承し、追加440戦の計画を別ディレクトリへ接続する。今回の起動範囲は**extra_001の初回2戦だけ**。A25赤seed26110140、C0→R0の同CPU・別fresh processの1ペア。残438戦は起動せず、2戦の全回収・独立監査後に停止する。主400戦の再実行・二重加算、追加未完備での採否判定、GPU・最終ZIP検査・投稿は行わない。

変更前の記録は`b90c729d`。事前840カード/73job、重み・NN・行動・報酬、順序、seed、固定2SE・相手/陣営保護、42個のnative helperは主比較から変更していない。主400戦の受理原票は絶対参照で保持し、起動前に全原票を再監査する。`campaign.json`のホスト/nativeの起動許可はextra_001の2戦だけで、primaryおよびextra_002～038を拒否する。

初回準備からの48時間期限**2026-10-23 00:11:26 UTC（09:11:26 JST）**を継承し、段階・再アップロードで延長しない。既保持原本/ZIP・未開始438戦を含む全440戦lease・将来ZIP/再試行各128MiBの予約2,835,207,276 bytes/5GiB、空き10GiB＋回収2GiB、最大5枠、CPU4/offline、warmupなし、公式/生成＋初回3秒、7.5GiB、試合1800秒、Notebook8時間を維持する。

ホスト側の監視だけに、ファイルロックによるAPI間隔1.2秒と共有Retry-Afterを追加した。GET・保存版SSE・POSTは共通の待機を使い、HTTP429後は期限まで全クライアントの新しいAPI要求を待機する。POSTの暗黙再送はしない。GETは60秒、SSE再接続は45秒、controllerは30秒。300秒無応答は従来通り新しい保存版ログから判定し、API runningで時計を戻さない。同条件の再アップロード前に最新終端状態を確認し、終端なら回収優先。5枠と時間/容量予算を超えず、旧試行も全回収する。重複の受理は得点で選ばず、POST先行順の最初の全監査合格に固定する。

stdlib/AST/mockの軽量24件に合格。固定全カード/42helper、2戦以外のホスト/native拒否、主400継承、初回全回収後の残438停止、実4セルとC0参照復元、未完備採否拒否、失敗・重複の扱い、元UTC期限、429の秒/日付ヘッダとGET/SSE共有、5枠時の再POST抑止・終端優先、POST1回lock、ログ監視継承を確認した。これはnative完走の保証ではなく、Kaggleの実測はこれから全回収で検証する。

正本は`state.json`、`runs/*/watch_state.json`、`job01/recovery_report.json`。完了は`finish.py`が全出力原票・最終GET・固定2カード・同CPU/初期物理/公開RNG・cold/RSS・全監視終了を再照合した後の`completion.json`で認定する。C++内部RNGは未取得。初回2戦だけで性能改善・R0採用は確定しない。
