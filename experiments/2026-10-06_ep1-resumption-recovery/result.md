# 回収処理の修正は成功、151はKaggle errorで停止

修正したtransport/controllerと継承・統計・段階検査8群は合格した（b6b558c）。確認済み14診断を実原票/NN/同CPU対で全再検査し、不足Blue/H4の通常A→EP1を新規151 v1に一度だけ保存した。開始時はrunningだったが、2026-10-06 19:31:47 JSTにerrorを検出した。

2026-10-06 19:35:07 JSTに最新APIを再確認。151 v1/kernel137310758の保存4セル、固定image、CPU/Private/offline、Input4 v2・11/102 v1と全API6原本319,901 bytesのSHAを照合。出力0・ログ[]・failureMessage空が継続する。対戦原票がないためシミュレータが開始したか、対戦エラー数、Kaggleエラー原因はいずれも未確認。旧129と同様の外形だが、同じ原因と断定しない。

修正した監視は今回はクラッシュせず、空出力をAPI6原本の保存後にfailed_recoveredへ記録し、全新規開始を停止して正常終了した。controller_failure.jsonは発生していない。監視76327/caffeinate76328は終了、実行中0、POST1回・再送0・後続POST0。別系統回収の処理はfixture5条件で検査済みだが、今回は実行中の別系統がなかったため実地確認は含まない。

継承診断14/16・新規0/2・性能0/160。288秒Blue/BlueF2の動作診断と性能比較は未検証、no_candidate_selected/not_evaluableを維持。EP1規則/NN/runtime/Agent/L50/ZIPと旧124/129/151の版・原本・lockを保持する。CPU/image/Input/コードのどれが原因かは断定せず、同じ実行を別slugで重ねることも、完全一致条件を緩めることもしない。

次はKaggleの [151保存版1](https://www.kaggle.com/code/masahirotatsuta/defence-ai151) の実行履歴に表示されるエラー情報を確認し、起動失敗を切り分ける。利用可能なstatus APIのSDK定義はstatus/failureMessageのみで、今回は原因文が空。ユーザーへ表示文の確認を質問済み。原因情報が得られたら、同じ規則/重み/固定条件を保持して不足2診断から再開する。自動で新規実行を重ねない。
