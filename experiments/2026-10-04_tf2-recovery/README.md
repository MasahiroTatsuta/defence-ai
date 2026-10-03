# TF2：エラー回収・ID検査修正・無人再開

## 原因と回収

defence-ai38版1/kernel136953050はAPI error。全126原本・35,582,660 bytesを回収し、保存版・4セル・設定・旧image・環境・コード・重み・原票SHAを照合した。
Notebookは1166.555秒で停止。TF1とTF1Sの両試合はsimulation1800秒/1800step/1801フレームまで完走し、Action failuresは空だった。
停止原因は検査器がプロセス固有の座標UUID文字列を直接比較したこと。元4ストリームの行動/NN/物理/RNGは一致していた。
旧API error、summary failed/error_matches=1、原票、POST lockを変更せず保持。修正前を3b31090へ保存した。
[回収記録](failure_result.md) / [固定回収証拠](failure_capture.json)。

## 修正と検証

修正したのは追加helperのshared_verify.pyだけ。IDの綴りはプロセスごとに異なるため、連番label・manager参照・entity共有関係を比較する。
無効UUID、重複label、同一manager/entity重複、参照関係の変更を拒否。track UUIDは同試合内の実共有UUIDと照合し、別プロセス間は一意label集合を比較する。
元4ストリームは全行・全フィールドを比較し、除外は事前宣言したadapter_seconds/measurement_secondsの2値だけ。

2つの実完走プロセス同士と保存TF1原票の全再現検査に成功。行動変更・UUID共有関係変更・alias等の負例と、二重POST/応答不明lock・最大2系統・段階条件・全160件集計の検査を含む軽量10群に合格した。
ASRC/Ray/torchのローカル実行なし。元30 helper、run_batch/shared_core/shared_runtime/shared_validate、Agent、NN、重み、提出ZIPは同一。

元失敗から完走済み2試合だけを毎回独立に再検査して診断として再利用する。失敗Notebook全体を成功へ書き換えず、旧記録エラー1も残す。
これらの性能標本追加は0。最初の1対を再POSTしない。[再利用検証](reuse_verification.json) / [軽量検査](verification.json)。

## 再開計画

| 段階 | job | 検証対象 | 新たに実行 |
|---|---|---:|---:|
| 共有弾読取り診断 | 1〜3 | 12 | 10（旧2を再検査して再利用） |
| A/TF2動作診断 | 4〜6 | 12 | 12 |
| 未使用seedの本比較 | 7〜26 | 160 | 160 |

計184対象・残り182新規試合。job1はローカル原票再検査専用、作成済みNotebookも送信禁止。
まずjob2/3のdefence-ai39/40をCPU最大2系統で並行開始する。
全12読取り診断が合格し死亡射手の生存飛翔弾を観測してから、A/TF2診断の最初の1対を開始。合格後に残り2本を並行開始する。
全24診断合格後だけ160比較へ進む。各系統の前回原票を再検査して次回を開始する。異常で全新規開始を停止し、別系統の稼働は保持して出力を回収する。
元失敗ディレクトリとこの再開ディレクトリは分け、旧controller/lockを再起動・解除しない。

CPU/Private/Internet Off/TPU Off、Input defence-ai4版2＋defence-ai11版1、元完走旧dockerImageを固定。
行動3秒/RSS7.5GiB/試合1800秒/Notebook6時間/復元45分。
L50 SHA 0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d、ZIP SHA a9044de9fb2d1d6feaaf4e656c9b4ace20089927f4f219def75d1ad0014f8d54。
本比較160件はseed26100410〜29、赤青、H4/BenchMark、A/TF2。診断と旧TF1を性能へ加算しない。
20 seedのH4対応差が正の2 SE以上（SE>0）、相手/陣営の負の2 SE悪化なし、全160原票・エラー0で独立追試候補とする。自動採用・ZIP更新なし。

## 監視操作

```bash
.venv/bin/python experiments/2026-10-04_tf2-recovery/controller.py --status
.venv/bin/python experiments/2026-10-04_tf2-recovery/controller.py --stop-new
```

`--watch`は排他lockで二重起動を拒否する。既に起動済みなら再度起動しない。
監視PIDにcaffeinateを結びつけ通常idle sleepを抑制。Mac電源/ネットワーク/蓋を開けた状態が必要。
手動sleepや蓋閉じでは開始済みKaggleが継続し、後続開始と回収はローカル監視再開待ちになる。
APIはfetch_kernel.pyのGET回収を使用。新規slugのPOSTは一度だけ、応答不明なら再送せず停止する。
[固定計画](campaign.json) / [実行仕様](execution.json)。全工程の所要時間は未測定。
