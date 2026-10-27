# 実Generatorの計測接続・監視回収と初回1対の検証

**固定R0対H4・赤側の通常／計測2ケースを完走し、中立性と全回収の独立再検査に合格した。**
同一seedの診断1対であり、強さの比較やO1学習の改善確認には加算しない。
[完了票](completion.json) / [独立再検査](independent_verification.json)

## 実装した接続

- 学習に使用した保存版294のEnvironment/Generator、固定相手adapter、Reward/Agent module、設定をSHAで固定。
  実Generatorの`execute`を使い、凍結R0をstrict CPU loadした。学習・optimizer・replay更新は行わない。
- [共通記録器](../../kaggle_nb/generator_score_recorder.py)を通常・計測の両群へ同じように接続。
  実観測、NN入出力/hidden/乱数、実際の行動抽選と選択確率、行動・報酬・step返却を記録し、元の戻り値を返す。
  追加forward・再sampleは0。計測群だけに終局得点のsidecarを保存し、元の教師値は変えない。
- [Kaggle専用runner](../../kaggle_nb/generator_score_runner.py)は通常→計測を別の新規プロセス・一時repoで実行。
  真の物理状態とShot/Hit、Crashを対戦側だけで保存し、Policyへ渡さない。
- 共通166ソース（426,614bytesのZIP）はprivate保存版444v1へ一度保存。
  全出力回収検査後、そのOutputを445v1のInputとして使用し、対戦Outputには参照票を保存した。
  R0 ZIPは既存401v1 Inputから全13 member/SHAを照合して使用した。元のZIPと重みは変更していない。

共通ソースZIP SHA: `11e3bba344ae7801cc2ebcb6af5a92b58e2e2a61b24ec2ed48b7a42834f9065a`。
R0 ZIP SHA: `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`。
[固定条件](protocol.json) / [ソース参照](source_input_reference.json) / [実装の固定SHA](build_manifest.json)

## 検証結果

未使用seed **26710000**、H4相手、R0赤側。追跡対象の全テキストを調べ、seedを含む18,716記録のSHAを保持した。
起動前にDataset v1、Input226/401v1、CPU枠0使用をAPIで確認し、保存版の実4セル/private/CPU/offline/固定image/Inputも回収後に照合した。
Python3.10.12、torch2.7.0+cpu、Ray2.46.0、4 CPU affinity、torch1 thread、warmupなし。
環境復元票は従来と一致し、既知の依存metadata不整合2件は残したまま、解消済みとは扱わない。

| 項目 | 結果 |
|---|---|
| 通常／計測 | 2完走、error0 |
| 観測・NN/hidden・行動・選択確率・報酬・乱数 | 全streamを許容差0で一致 |
| 物理状態 | 各279フレーム（reset＋278 step）、初期設定も一致 |
| 実Generatorのepisode | outcome/score/reward/adapter等を一致 |
| 全圧縮moment | 各18 block、SHA・展開bytesとも完全一致 |
| 推論回数（各ケース） | R0 956回、H4 854回、追加forward0 |
| 最大行動処理時間 | 0.441661秒 |
| モデル構築＋初回処理の最大 | 0.852140秒 |
| 生成プロセスの最大RSS | 1,018,667,008bytes（約0.949 GiB） |
| 全回収 | 444v1の8＋445v1の186＝194原票、全SHA一致（inventory自身も別SHA照合） |
| 全回収bytes | 4,674,319bytes、欠損・除外0 |
| native失敗／再POST／HTTP429 | 0／0／0 |

実Generatorの関数全体をstdlibの偽依存で実行する検査、応答不明POSTでも監視を起動する検査、旧版を含めた再試行予算拒否など、
**軽量49件合格**。共通ソース用の実4セルもローカルの一時パスで往復検査した。
これらをnative合格へ流用せず、上のKaggle実測と全回収で別に確認した。[起動前検査票](checks.json)

## 得点計測で確認できたこと

この診断はR0の敗戦で、834秒にELIMINATION。Blue/H4は発射13・Hit2、Red/R0は発射6・Hit2。
R0の公式得点Sは **0.25384615384615394**、候補教師値Uは **−0.4923076923076921**。
旧教師値は負けの−1のまま。物理原票の全10 Fighterの弾数差と全Shot/Hitから独立計算した値が、計測票と一致した。
1 seedの勝敗・S/Uの差を、O1による強さの改善や採否の根拠にはしない。

凍結学習設定の`record_hidden_in`は実際に`false`だった。保存hiddenを扱うコードが存在することと、有効化されていることは区別する。
今回の診断では実推論に渡ったhiddenの前後を比較したが、保存設定は変更していない。
hidden/burn-inに関する追加診断はO1の変更因子へ混ぜず、別課題として残す。

## 監視・予算・残る範囲

低負荷controller30秒、状態GET60秒、保存版SSEと`response_watch.py`の300秒無応答検出を接続した。
POST応答不明時も一意slugの監視を残し、同条件再POST時は旧版も終端・全回収まで追う。
今回この再試行経路は軽量検査までで、実際の無応答再POSTは発生しなかった。
全controller/watch/SSE/無応答検出/caffeinateは終了確認済み。実行中・回収待ちは0。

起動11:57:00 UTCから全回収12:10:46 UTCまで約13分46秒。元の4時間期限は変更していない。
共通ソース16 MiB＋初回対48 MiBは診断512 MiBの内数、CPU再試行枠128 MiBは未消費。
全工程予約9.047465 GiB／承認10 GiBを維持し、付帯記録も64 MiB枠内。
実測が小さかった分を将来予算から控除していない。

**残りはH4青・B26赤青の通常／計測3対6ケース**。今回のrunner/記録器は最初のH4対専用なので、B26の提出Policy直結経路への記録接続が必要。
別相手/陣営の中立性、非同期学習で記録時間が重み受信順へ与える影響、GPU疎通/学習、性能比較は未確認。
C++内部RNGそのものは取得しておらず、公開RNGと物理・イベント・実データ列で比較した。
今回の診断を新候補の最終実ZIP検査へ転用しない。

再検査は次のコマンド。実ASRC/NN/Rayをローカルで起動しない。

```bash
.venv/bin/python experiments/2026-10-27_o1-generator-native/audit_native.py
```
