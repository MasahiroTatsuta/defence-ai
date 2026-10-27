# 残り3条件の計測接続・中立性検証

**H4青・B26赤青の通常／計測3対6ケースを完走し、全回収と独立再監査に合格した。**
初回H4赤の2ケースと合わせて、予定した4条件8ケースの検証が完了した。
合格済みのH4赤・H4青は再実行していない。性能比較への加算・学習・重み変更は0。
[完了票](completion.json) / [独立再監査](independent_verification.json) / [最終確認](final_verification.json)

## 結果

| 条件（R0の陣営） | seed | 保存版 | 各ケースのstep／moment block | 最大初回処理 | 最大RSS |
|---|---:|---|---:|---:|---:|
| H4・青 | 26710100 | 447v1 | 223／14 | 0.659346秒 | 0.944 GiB |
| B26・赤 | 26710101 | 451v1 | 218／14 | 1.013871秒 | 0.956 GiB |
| B26・青 | 26710102 | 452v1 | 221／14 | 0.872213秒 | 0.951 GiB |

全3対について、次の記録を許容差0で照合した。

- 観測、実NN入出力（logits37/hidden512）、実行動・選択確率、報酬、Python/NumPy/Torchの乱数状態。
- 初期設定、全Fighter/発射済みMissileの物理記録、Shot/HitとCrash、終局。
- 実Generatorのoutcome/score/reward_total、policy_map、固定相手adapter情報。
- **各14 block、計42組の圧縮momentのSHAと展開bytesが完全一致**。
- 全10 Fighterの初期弾数−残弾と全Shot/Hitから再計算した公式得点S/Uが計測票と一致。

最大行動処理時間は0.633222秒、モデル構築＋初回処理は1.013871秒、生成プロセスRSSは約0.956 GiB。
3秒/7.5 GiB、CPU4/offline、torch1 thread、warmupなしの条件を維持した。
Python3.10.12/torch2.7.0+cpu/Ray2.46.0、固定image/Inputと保存された実4セルも照合した。
既知の依存metadata不整合2件は従来の環境票どおりで、解消済みとは扱わない。

今回の**全7保存版・649原票・14,071,886bytes**を回収し、全SHAを再照合した。
初回の2保存版・194原票を合わせ、**計9保存版・843原票・18,746,205bytes**を検証済み。
inventory自身も完了票へ別SHAで結び付けている。
採用した6ケースはerror0。接続失敗1版と重複ソース版も保持し、成功や独立試合へ加算していない。

## B26の接続

[runner](../../kaggle_nb/generator_score_rest_runner.py)と[記録器](../../kaggle_nb/generator_score_rest_recorder.py)を初回用とは別に追加した。
凍結Generatorの固定相手adapterを使い、B26は提出Policyを1陣営1個だけ生成・resetし、4機別のhiddenを維持する。
既存の提出Policy/forward observerで内部の実NNを観測し、外側のモデル推論・行動抽選を追加しない。

B26は以前の固定比較と同じ**epoch26／更新13,125回**、重みSHAは
`94c8437631cb7d545653b844ec237757de614652c1cb79e12246854a75bcb7e9`。
270v1 Inputの証明書と重み、401v1 Inputの共通パッケージから投影し、全13 memberを照合した。
両陣営・両ケースで315 tensorのstrict一致、cold modelが1回、factory/reset各1回、4機の名前、実forward数とPolicy呼出し数の一致を確認した。
外側の推論・抽選、追加forward、warmupはすべて0。

R0は既存のe30/update13855を維持し、ZIP SHA
`62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`と重みを変更していない。
`record_hidden_in=false`、gamma、密報酬、モデル設定、optimizer/replayも変更していない。

## 検出した接続不備と対応

最初のB26赤448v1は、freshなEnvironmentのreset直後に`rewards`属性がまだ存在せず、凍結adapterの初回参照で失敗した。
軽量fixtureが空辞書を作っていたため、当初のテストではこの差を検出できていなかった。
**80原票365,872bytes・POST lock・v01コード/ソース束を保存してから修正**した。

補正は、属性が未定義の初回だけPolicyへ報酬0.0を渡すもの。
Environmentへ属性を書き足したり、既存の報酬・step後の報酬を0に置き換えたりしない。
未定義状態のfixtureを追加し、修正前の例外再現、初期報酬0の参照とのepisode/RNG一致、既存報酬維持を回帰検査した。
**軽量61件とソース4セル往復・3条件のNotebook構文検査が合格**。
[失敗の記録](fresh_reward_incident.json) / [修正範囲](fresh_reward_revision.json) / [検査票](checks.json)

変更したInput memberはrunnerの1件だけ。v01の束・原票はそのまま残し、v02を別名保存した。
合格済みH4青の証拠を明示的に継承し、同じseed・重み・条件でB26赤を451v1へ再実行した。
これは接続の補正であり、既存GPU学習で初期報酬の扱いを変更・検証したことにはしない。

## 監視・予算

修正版共通ソースの449v1は保存版ログが300秒無応答となり、同条件で450v1へ自動再POSTした。
449も監視を続け、両版の終端・全出力・同一ソースの全memberを確認した。
Scriptの30秒検知/60秒GET/SSEを使い、完了・新エラー・対応が必要な変化を中心に確認した。
修正再実行1回、無応答再POST1回、HTTP429は0。
全controller/watch/SSE/無応答検出/caffeinateは終了確認済み、実行中・回収待ちは0。

- 元の期限 **2026-10-27 15:57:00.311436 UTC**は維持し、全回収は**13:55:08 UTC**に完了。
- 全工程予約 **9.047465 GiB／承認10 GiB**を維持。
- 診断512 MiBは、初回64＋今回160＋学習後資源288 MiBを保持。
- 再試行の保守予約は別枠CPU128 MiBのうち**80 MiB**。付帯記録も64 MiB以内。
- 実測が小さかった分を将来予算から控除せず、原本の削除・間引きは0。

## この検証の範囲と次工程

今回のSはH4青0.85、B26赤0.754545、B26青0.218182だった。
それぞれ1 seedの診断値であり、勝敗や得点を性能改善の根拠にはしない。
実測は全件ELIMINATIONで、計測probeのTIMEUP/PENALTY native例、C++内部RNGそのもの、別CPU、
非同期学習で記録時間が重み受信順へ与える影響は未確認。

次はO1教師値の学習側接続、固定batchでの対照検査、GPU残枠/同GPU/全試行8h予算の確認、両群のGPU疎通。
学習・性能比較・新候補ZIPの検査はまだ実行していない。

再監査コマンド（ローカルでML/Ray/ASRCを起動しない）:

```bash
.venv/bin/python experiments/2026-10-27_o1-generator-rest/audit.py
```
