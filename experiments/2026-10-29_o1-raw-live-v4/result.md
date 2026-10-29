# O1_raw Source公開・初回GPU疎通の確定結果

GPU上限を、過去の失敗消費も含む累計13時間へ変更した。承認原本はapproval.json。保持上限10GiB、採否境界、seed・重み・学習条件は維持した。

## 公開・実行

- 新Source: masahirotatsuta/defence-ai475 v1、private/CPU/offline。117ファイル、archive SHA256 fd861f3a4f1e60e7f6b06696021561704f892194908ccfc44b3e85801103f12e。
- GPU疎通: masahirotatsuta/defence-ai476 v1、T4/private。固定Input475/270/401と配布Dataset v1、実4セル/全SHAを照合。
- CtrainとO1_rawをそれぞれfresh R0/optimizer/replayから4完走・32更新、正常終了。同じT4 UUID、同じ4scenarioと初期物理条件を照合。
- 各群の実Trainer batch、終局/paddingの12ケース、原版損失数学、全損失/勾配/clip/Adam/RNG、密報酬経路の不変、315tensor strict CPU再ロードに合格。
- NaN/Infは既存actor advantageガード、float32で有限な1e20教師の損失overflowは固定batch数値ガードで拒否。理由を含むv4schemaで独立監査。

## 回収と失敗対応

成功した475/476は368原票60,526,756bytes。全保存4セル、全API原票・SHA、環境/Input、native票を独立再検査し、smoke_gate.jsonを発行した。470/472/474の失敗もすべて原本のまま残し、それらの途中4試合を成功へ加算していない。新rawルート4組は合計929原票148,848,818bytes。

検査側の3問題を修正した。UPGOは低い終局値の変更を有効actor行へ伝えないことがあるため、原版compute_lossへ同raw batchを渡して全結果の厳密一致を要求する。float32で教師が従来値と同じケースでは全損失・勾配・更新の一致を要求し、教師が変わるケースではcritic応答を要求する。NaN/Infの既存ガード文言を正確に認識し、無関係な例外は通さない。正の範囲外教師によるactor変化・非ゼロ勾配、全数値検査、2SE/p境界は維持した。

10件の軽量境界/gate検査と実UPGO反例1件、Source/4セル/予算/seedの公開前検査に合格。MacでML/Ray/native対戦は起動していない。

## 精算と次工程

累計GPU消費16,892.823秒（4時間41分32.823秒）、承認46,800秒に対し残29,907.177秒（8時間18分27.177秒）。本学習24,400秒＋検査限定再試行1,800秒を予約しても上界43,092.823秒、余白3,707.177秒。API予約・未精算・実行中GPUは0。全保持保守予約9,662,972,921bytes/10GiB、旧raw3組の追加95,794,549bytesも検査再試行pool256MiB内、付帯記録77,249,990bytes/128MiB。

全controller/SSE/無応答検出プロセスは終了。監視待機中の定期モデル呼出しは0で、スクリプトの完了/要対応イベントだけで復帰した。

本学習、CPUの強さ比較、新O1提出ZIPはまだ未実施。次は475の同じSourceと476の全回収smoke_gateをInput固定して本学習へ接続する。古いSource/旧STOP/8h履歴は保持し、旧ゲートをraw本学習へ流用しない。疎通8試合は性能標本ではなく、強さの改善は未確認。
