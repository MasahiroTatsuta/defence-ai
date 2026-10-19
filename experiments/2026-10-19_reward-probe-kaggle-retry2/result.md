**追記：残6戦も完了し、全8戦・4対を検証済み。[最新の全体結果](../2026-10-19_reward-probe-remaining/result.md)。以下は最初2戦完了時点の記録。**

# 最初2戦の実測・全回収完了

2026-10-19、[defence-ai285保存版1](https://www.kaggle.com/code/masahirotatsuta/defence-ai285)でC0対H4・C0赤・seed26110100の通常/詳細2戦が完走し、Kaggle側と回収後の独立監査に合格した。同じR0報酬を両群で有効化し、詳細側だけ項目別計測する比較。強さの比較ではなく、性能加算0。

## 確認できたこと

- 共通NN/hidden/公開RNG/行動10,172行、物理253フレーム、真値36イベント、返却報酬252行、終局結果が厳密一致。NN・挙動の許容誤差0。
- 3報酬callbackの5,796配賦に欠損・重複なし。元の式順序でfloat再生が完全一致し、各項目の再集約に生じる丸めは明示した上限内。項目CSVは123行。
- 通常/詳細の行動最大は0.797775454 / 1.635314038秒。既存の保守的上限も1.497486047 / 2.527224879秒。RSS最大0.862259 GiB。3秒/7.5GiB・CPU4・offline・cold開始を維持。計時差の全てを計測のオーバーヘッドとは断定しない。
- 保存実4セル・Private・CPU/offline・固定image/Input・環境・helper/計測ソースを照合。API出力150本＋API原票5本、計155原票9,201,231 bytesを全回収し、全SHA/サイズとKaggle側inventoryを照合。
- 実開始16:31:45 JSTをSSEで確認。API completeは16:46:37 JST。全監視/SSE/caffeinate終了、実行中・回収待ち0。

## 修正と失敗の保存

283と284は通常各1戦完走、詳細は初期化で停止。283はPython非公開getPAlive/Hit/Crashへの照会、284はルーラーの対象外通常戦闘機へのalive照会が原因。公開_getPDownImplへ元C++と同じ引数を渡し、元と同じalive/elimination対象に絞る修正と回帰を追加。軽量15群合格。

前2回の全296原票14,730,536 bytesとエラー/POST lockを保持し、native inventory各37本も全SHA照合。再実行は同じ重み/seed/R0/制限で通常側から行い、旧通常2戦は新対へ流用しない。全3回451原票23,931,767 bytes、完走計4・初期化失敗2を区別する。

## 原票・範囲

- [全体完了票](overall_completion.json)、[回収報告](job01/recovery_report.json)、[保存版込み独立監査](job01/saved_version_audit.json)
- [項目別報酬CSV](term_summary/terms.csv)、[項目集計の検査](term_summary/summary.json)、[3回の固定条件照合](condition_check.json)

項目集計は配賦済み・割引前の記述値であり、advantageや学習効果ではない。今回確認したのはH4赤の1対のみ。残6戦（H4青・固定L50赤青）は未開始で、計測の一般的な中立性はまだ未確定。C++内部RNG状態の直接比較も範囲外。改善採用・新学習・性能比較・提出は行っていない。
