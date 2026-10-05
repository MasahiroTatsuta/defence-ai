# 再推論の修正・全9状態の回収完了（2026-10-05）

検査器を修正してKaggleで再実行し、**9/9状態すべての回収・独立原票検査が完了**した。元入力の行動・LSTM遷移・Python/NumPy/torch RNG advanceを9/9で完全再現し、同入力の再計算も9/9一致した。

前回射撃の6入力だけを無射撃one-hotに変える5状態では、5/5でlogitsと推論後hiddenが変化し、3/5で取得行動の操縦（pitch 1例、turn 2例）が変化した。target/shotInterval/shotThresholdの取得値は5例すべて同じ。入力を変えない軌跡対照4状態はlogits/hidden/行動/RNGすべて一致した。4状態が全部無射撃入力であるという意味ではない。

これは「保存した当該状態の射撃6値を変えるとNNの操縦出力も変わる」という1判断の入力効果である。異なる入力履歴の完全な対戦軌跡や勝敗は測定していない。3/5を勝率や改善率へ変換しない。TF2の性能差0.975 SEによる不採用、正式no_candidate_selected、現行Agent/L50/ZIPは維持する。

## 9状態の結果

| 条件 | 時刻・機体 | logits / hidden | 取得行動の変更 |
|---|---|---|---|
| 26100410 / Blue / BenchMark | 174秒 Blue/BlueF3 | 両方変化 | pitch: 7→5 |
| 26100423 / Red / H4 | 228秒 Red/RedF2 | 両方変化 | turn: 9→3 |
| 26100425 / Red / BenchMark | 198秒 Red/RedF2 | 両方変化 | turn: 4→0 |
| 26100412 / Blue / BenchMark | 207秒 Blue/BlueF3 | 両方変化 | 一致 |
| 26100418 / Red / H4 | 273秒 Red/RedF4 | 両方変化 | 一致 |
| 26100414 / Blue / H4 | 300秒 Blue/BlueF4 | 両方一致 | 一致 |
| 26100414 / Blue / H4 | 300秒 Blue/BlueF3 | 両方一致 | 一致 |
| 26100414 / Blue / H4 | 300秒 Blue/BlueF2 | 両方一致 | 一致 |
| 26100414 / Blue / H4 | 300秒 Blue/BlueF1 | 両方一致 | 一致 |

## 修正と確認

元モデルの実Tuple/Dict順・各head長を使い、targetはdummy＋enemy observation mask、他headは元action mask/all-zero fallbackに対応づけた。NaN/+inf/合法スロットの-inf/禁止マスク未適用を拒否し、hiddenは全値有限を要求する。正常な-infだけを禁止スロットで許容する。

最初の状態は有限32、禁止対象-inf 5、NaN/+inf 0、hidden 512値全有限。9状態×元入力/再計算/介入または対照の記録対象27推論すべてで同条件に合格。元9出力の禁止-inf数は5/3/0/0/2/4/4/4/4、合法logitsは全有限。前回の停止は正常なmask-infの検査不備であり、今回NN出力を0へ置換して通したものではない。

logitsはdtype/shape/C-order元bytes/base64/byteSHAとfingerprint、hiddenは型付き元bytesを保存。標準ライブラリで独立IEEEデコードし、全数値・fingerprint・マスクと異常数を照合した。元行動/hidden/RNGの再現を省略せず、親特徴の射撃6値以外のbytes・全マスク不変も検査。元Agent/L50/ZIP/30 helper/依存版/旧image/9状態SHAは不変。Macで保存pickle/torch/Ray/ASRCを起動しない。

## 実行・回収

- [defence-ai68](https://www.kaggle.com/code/masahirotatsuta/defence-ai68) v1 / kernel137106004: 最初1状態。95原本・23,221,427 bytes、Notebook内3分31.2秒。
- [defence-ai69](https://www.kaggle.com/code/masahirotatsuta/defence-ai69) v1 / kernel137106548: 最初1状態の独立検査成功後に残り8。186原本・24,310,193 bytes、Notebook内6分32.3秒。

計281原本・47,531,620 bytesを全SHA/実版/4セル/旧image/CPU/Private/offline/Input4 v2＋11/64/65/66 v1/環境/Agent/L50/ZIPで照合。監視の各回収検査に加え、両verify_jobを独立再実行して報告との完全一致を確認。最後のGETでも両v1 complete/コード/設定不変を確認。

監視は09:51:07→10:08:33 JST、17分26.2秒で正常終了。PID49148/caffeinate49149終了、実行中/待機/失敗0。今回追加対戦0・性能標本0・新規学習0。元12診断は再利用前に原票から再検査合格、旧67 v1のerror/failed原本/lockを保持。変更前d87517f、実装fc8fcbb。

[全独立検査とSHA](final_recovery_verification.json) / [9状態CSV](snapshots.csv) / [分析JSON](analysis.json) / [最新GET](final_api_observation.json) / [次の作業](next_steps.md)。
