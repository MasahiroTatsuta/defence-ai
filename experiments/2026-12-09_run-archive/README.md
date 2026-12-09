# 判定が出た探索6つの原票の Release 退避と手元削除（2026-12-09）

- 経緯：12/09 12:57 JST、HG探索・LCC・EVFC・PD2C・RCC の5つの controller が起動前の空き容量の確認（12GiB、POSTの前）で止まった（空き12.22GiB、見張りの自動再開の基準12.25GiBに届かず）。ユーザーが「退避して消す（推奨）」を選んだ。
- `archive.py run`：E2L・EVF・RC・PD2・EV1・LC の各探索dirの `runs/` 内の Git対象外ファイルを dir ごとに1つのZIPにし、非公開Release `runs-2026-12-09` へ上げ、取り直してZIPのSHA・大きさと全memberのSHA・大きさを台帳と照合し、合格した dir だけ手元のSHAを確かめ直してから消した。`runs/` の外（凍結ZIP・候補ZIP・Git管理のファイル）は触っていない。
- 結果：6ZIP・2,330,694,422 bytes、**75,652ファイル・2,637,721,530 bytes を照合のうえ削除**。台帳は `ledger.json`（member ごとの SHA・bytes）。
- 途中の出来事：RC探索の先頭jobのログ follower（pid 42251、12/06 から親の controller が終わった後も動き続けていた）が `runs/exploration_0_01/live/state.json` を書き続けていたため、1回目は RC の照合で止まった（E2L・EVF の2つは削除済み）。follower を止めて再実行し、残り4つも完了した。
- 空きは 12.22 → 23.06 GiB（途中で別の作業でも空きが増えた）。止まっていた5つは見張りが 15:30 に自動で再開した。
