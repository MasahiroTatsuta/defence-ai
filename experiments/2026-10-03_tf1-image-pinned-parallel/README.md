# 実行イメージ変更の修正と2系統のTF1評価

**2026-10-04全回収完了**: 全19回/再開148件＋旧12件＝160件/80対・対戦エラー0を独立に再検査。対H4のTF1−Aは＋0.056761/SE0.048223（1.18 SE）で2 SE基準未達、今回は採用しない。実行中/未開始0、監視器は終了。固定L50/ZIP維持、手動POST0。[最終回収結果・性能・検査](final_recovery_result.md)。以下は以前の履歴。

**2026-10-03 22:59:44 JST完了分回収済み**: 第1〜8回64試合/32対・対戦エラー0を独立に再検査成功。今回追加記録48試合、旧12件と合わせ76/160・not_evaluable。依頼時点の完了分に対象を固定し、実行中第9・10回の終了は待たない。監視器を保持、手動POST0。[今回の回収結果](recovery_through_08.md)。以下は以前の履歴。

**2026-10-03 20:12 JST回収済み**: 第1・2回の16完走/8対/エラー0を原票で独立に再検査成功。旧12件と合わせ28/160件、性能not_evaluable。第3・4回の16件は並行running、残り116件未開始。監視器PID24467が自動回収・検査・順次開始を継続中。[回収結果と検査](recovery_through_02.md)。以下の開始時の数値は履歴。

**2026-10-03修正・再実行済み**: 旧imageの実機復元検査成功。第1回defence-ai18版2と第2回defence-ai20版1を各8件、CPU2系統で開始し、18:52:46 JSTに両方runningを確認。16実行中/132未開始、検証済み本評価12件・not_evaluable。監視器PID24467が回収/検査/以後17回の開始を行う。[開始記録・監視・時間見積もり](launch_result.md)。以下は開始前を含む実装記録。

元defence-ai18保存版1の69出力＋API4件を回収・再検査。環境復元時に新Kaggleイメージから
`/usr/bin/python3.10` がなくなっていたため停止した。対戦開始0、対戦エラー0、環境構築エラー1。
旧12完走/6対は保持し、性能の追加標本は0、残り148件。
[失敗の全原票検査](failure_recovery.json)。変更前保存840f810。

修正はAPIのdockerImageとdockerImagePinningType指定。元検査を緩めず、完走済みdefence-ai17と同じ
`gcr.io/kaggle-images/python@sha256:dafd4ce5668bbf1ad422e4c109e0f18c9623c3a7c7f48b0235f13142755c40b9`
へ固定する。[公式API実装](https://github.com/Kaggle/kaggle-cli/blob/main/src/kaggle/api/kaggle_api_extended.py)、
[公式環境仕様](https://www.kaggle.com/docs/notebooks)。

環境確認用defence-ai19版1/kernel136890775を2026-10-03 18:33:56 JSTにPOST1回開始。
実保存4セル/CPU/Private/Internet Off/Input2点と要求した旧イメージの実指定を照合。
対戦0の環境復元・指定ライブラリ・固定L50検査を回収確認してから、本評価を再開する。

## 148件の2系統割当

ユーザーの並行実行指示を受け、従来の全過去回収待ちを改訂。
[固定計画](campaign.json)、計画ID1c29ee2d6aa3617e48444a82087186f981bb31cb597efd915a9fc432a6773c5a。
148件には第1回8件の再試行を含む。その先は140件で、追加148件の別実験は開始しない。
元Notebook19件の全コード/元30 helper/Agent/固定L50/全原票/160カード/20 seed/対/統計を維持。
各Notebook内の対と順序を保持し、独立した対の壁時計順だけを並行化する。

奇数回76件と偶数回72件を別CPU Notebookで進め、同時実行は2件まで。
第1回はdefence-ai18版2、以後の18回はdefence-ai20〜37版1で回収先を独立させる。
1回8件（最後4件）/全体6h/対戦外側1800秒、行動3秒/RSS7.5GiB/adapter0.25秒を維持。
各系統の全過去原票を再検査してから次を開始する。失敗なら全体の新規開始を停止し、
既に動く別系統は中止せず原票を回収する。POST前lock・応答不明時再送禁止を維持する。

完走を再検査した旧12件を1回だけ結合。環境診断・既存診断18件・旧中断試行を加算しない。
途中の順序/seed/評価終了条件/候補の変更をしない。全160原票までnot_evaluable、正式採用に独立追試が必要。
ローカル監視器は標準ライブラリで照会・回収・検査・次回開始を行い、シミュレータを起動しない。

## 検査と監視

[軽量検査](verification.json)。0対戦環境確認の全4セル・代用復元3プロセス・固定L50一致、
旧imageの要求/保存・3秒/7.5GiB・CPU/offline、403の不存在証明、古い照会/二重POST/image差替え拒否を確認。
19回/148カードを2系統へ一度ずつ割当し、応答不明jobの再送禁止・実行中再送なし・停止指示・失敗時新規停止を確認。
ローカルASRC/Ray/torch起動なし。元148代用対戦・集計20 seed SEの検査も変更していない。

```bash
# 状態を見るだけ（実行開始なし）
.venv/bin/python experiments/2026-10-03_tf1-image-pinned-parallel/run_campaign.py --status
# 新規開始を止める。Kaggleで実行中の試合はそのまま終了・回収する
.venv/bin/python experiments/2026-10-03_tf1-image-pinned-parallel/run_campaign.py --stop-new
# 監視開始（起動済みなら排他lockで拒否。各POSTは個別lockで保護）
.venv/bin/python experiments/2026-10-03_tf1-image-pinned-parallel/run_campaign.py --watch
```

監視を続けるにはMacと通信が稼働している必要がある。Macが停止してもKaggleの開始済み試合は継続するが、
次回の自動開始・ローカル回収は監視再開まで進まない。監視器はGitを変更せず、原票と検査報告を実験ディレクトリへ保存する。
