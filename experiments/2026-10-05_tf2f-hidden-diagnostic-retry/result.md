# TF2F hidden状態の切り分けと再開（2026-10-05）

[defence-ai94](https://www.kaggle.com/code/masahirotatsuta/defence-ai94) 保存版1 / kernel137116037はcomplete。83実行成果物＋API6原本、計89件 / 23,362,272 bytesを全サイズ/SHA・実版・4セル・旧image・CPU/offline・Input・環境・元helper・Agent/L50/ZIPで独立検査し、監視器の報告と別のverify_job実行結果が一致した。Macでpickle・torch・Ray・ASRCを起動していない。

旧64と今回70のBlueF3/174秒の保存状態を、KaggleでSHA照合後に読込み、型/shape/dtype/元bytesを保存。観測・行動・推論前後RNGは同じだが、hidden512成分の推論前488成分・後489成分が異なり、最大絶対差はともに2.491474151611328e-5。両状態は有限で、表現形式だけの差ではない。

それぞれの保存入力・hidden・RNGから元推論、同入力反復、版70と同じNN出力検査処理ありの推論を実行。両状態とも反復/出力検査あり・なしのlogits/hidden/取得行動/RNGがbytesまで一致。旧状態は保存元の行動・hidden遷移・RNGを完全再現した。70状態は行動/RNGが再現したがhidden遷移は完全再現せず、保存後状態との差463成分・最大2.1457672119140625e-6。

今回CPUはAVX2 / Intel Xeon 2.20GHz。出力検査の追加が同じ固定状態の1判断を変えないことは確認できた。70との計算環境差は可能性だが、元70のCPU情報がなく原因は未確定。今回の診断だけで全軌跡における副作用なしを保証したり、hidden一致を許容誤差へ変更したりしない。

版70の完走基準側1件は再利用しない。修正後の最初TF2S/TF2F対で旧全アンカーと元/介入NN状態の完全一致を再検証し、失敗なら後続停止。合格後に残り10診断、全12合格後のみ160比較へ進める。[修正版の段階監視](../2026-10-05_tf2-feedback-channel-retry/README.md)。

先行93では失敗版70のOutput InputがAPI invalidKernelSourcesで拒否された。APIは93 v1/kernel137115801を保存して実行したが70 Inputを除去し、元コードがスナップショットを探せずerrorとなった。83原本を回収・SHA照合し旧POST lock/不明受理報告/失敗を保持。94では回収済み70スナップショットbytesをPrivate Notebookへbase64同梱し、実行前SHA確認した。失敗版70のOutputを再Input指定せず、93へPOST再送もしない。

対戦追加0・学習0・性能標本0・正式no_candidate_selected。94の監視/idle sleep抑制は終了済み。診断の正常終了をTF2F対戦の成功や改善と扱わない。

[独立検査と数値](analysis.json) / [全原票検査報告](job01/recovery_report.json) / [出力の原本台帳](job01/recovered/inventory.json)。
