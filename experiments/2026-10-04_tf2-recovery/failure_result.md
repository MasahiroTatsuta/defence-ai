# TF2初回の失敗回収：対戦は2完走、ID比較の検査器不備

defence-ai38保存版1/kernel136953050はAPI error。元126ファイル/35,582,660 bytesのSHA/サイズ、
保存4セル・旧image・CPU/Private/offline/Input・指定環境・元30 helper/追加4 helper・Agent/固定L50を照合した。
監視器PID33502とcaffeinate33503は正常に停止し、job2以降は未開始。

元Notebook summaryはfailed/error_matches=1/登録完走1件を保持する。
2つの対戦プロセスは各simulation1800秒・1800step・1801物理フレームまで完走、全manifest.completed=true、
Policy action_failures=0。2試合目の単独検査後、ペア照合で停止したため、summaryへ2件目を追加する前に終わっていた。
既存の失敗状態・原票・POST lockを変更しない。性能標本の追加は0。

停止原因は`equal_full()`が各独立プロセスで新しく生成される内部CRS/track UUID表をbyte同一と要求した検査器の不備。
元検査器の失敗を再現し、その前に全物理/NN/観測/行動/キュー/RNG/fallbackの4ストリーム一致が通ることを確認した。
元の時間除外2項目だけを維持する。実射撃条件や共有弾判定を変更する必要はない。

修正はraw UUIDの文字列同一性を、各試合内のUUID表の妥当性・一対一性と正規化後のラベル/参照関係の比較へ置き換える。
全ストリームの値比較は維持し、参照ラベルの取り違えや欠損を通さない。
同じディレクトリと自分自身を比べる旧軽量fixtureだけでは検出できなかったため、異なる実プロセスの2原票と
UUIDだけの違い/参照関係改変/行動改変のfixtureで再検証する。

変更前保存用の[回収検査](failure_capture.json)と[旧監視状態](old_controller_snapshot.json)を固定した。
修正後に完走2原票を全再検査して診断にだけ再利用できるかを判定する。
元API error/summary failed/記録エラー1は成功へ書き換えず、再利用する場合も出所と失敗履歴を明記する。
