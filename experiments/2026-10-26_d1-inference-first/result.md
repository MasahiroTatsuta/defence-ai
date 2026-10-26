# D1推論選択：実装・初回CPU4戦を全回収（2026-10-26）

**再学習なしのD1を実装し、Kaggle初回4戦・全回収・許容差0の計測中立性まで完了。強さは未確定、現行R0を維持する。**

[残課題の比較](analysis.md)でD1を第一試験、NR1標的変更を次候補、相手分布/カリキュラム/相対入力の再学習を後順位とした。
射程拡張の旧主80戦は平均発射数F7.9→Rcap15.05、命中率の試合平均0.18337→0.07437、命中イベント平均1.375→1.0。
[旧原票の内訳](rcap_retrospective.json)として、単に発射を増やす案の優先度を下げた。原因の確定や新性能標本ではない。

## 実装

getUserPolicyのisDeterministic False→Trueの1か所だけを変えた。
配布のDiscrete行動分布は抽選から最頻選択になる。NNは元々evalで、学習の探索率やtorchの決定論設定の変更ではない。
学習重み・NN・観測・報酬・射程0.5・他設定を維持し、__init__.py以外の12 memberはbyte同一。
変更前をコミット保存、ASTで許可したbool差分だけを検査し、[軽量15項目](verification.json)合格。
実factoryが返したPolicyの選択フラグとソースSHAも側録。追加forward/抽選/warmupはない。

実験ZIPは13flat/4,538,974 bytes、SHA256 `634c8aec317f4fc7056ba24060e1338161e924a1ce2e48077e867cb353d8ca66`、submissions/Desktop同一。
**実験候補であり、提出推奨ZIPではない。** 旧readyはSHA `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13`のまま。

## 初回試験

|試験|結果|
|---|---|
|431 v1：固定B26/赤/seed26600000、F→D1|2完走/error0、同CPU/初期物理/公開RNG一致、manager/factory設定差分0|
|初回スコア|F0.25、D10.85。1seed/赤の診断のみ、性能標本/採用へ加算0|
|最初のNN推論|観測/NN出力/hidden遷移/抽選前RNGが同一、その後選択方式が変わることを照合|
|432 v1：D1通常→詳細|2完走/error0。NN/hidden/全行動/公開RNG/物理/射撃/返却消費報酬/終局を0許容で一致|
|公式最大応答|0.827904秒|
|factory＋初回モデル読込み込み最大応答|0.854336秒 / 制限3秒|
|最大RSS|0.863449GiB / 制限7.5GiB|
|回収|全358原本/14,167,071 bytes、保存4セル/CPU4/private/offline/image/Input/実ZIP/全SHAを独立検査|
|controller起動～全回収|34.08分、再POST0/失敗試行0|

中立性の一致はcommon7,815行/物理trace162行/実Shot対応13行/真値イベント15行。
新記録だけを全試合終了後にgzip9へ変換し、7,964,032→6,031,619 bytes。
解凍後全byte/行/SHA・変換前後の検査結果が一致、過去原本の変更/削除0。

配布Fightは両側Policyで公開RNGを共有し、D1の抽選省略で相手の抽選列も変わり得る。
初回の勝敗差を「自機の行動揺れが減ったから勝った」という機序証明にしない。
今回1seed/赤/B26だけで、両陣営・他相手・独立seedの強さ/候補最終実ZIP7戦/Public動作は未確認。
既知依存metadata不整合2件・C++内部RNG・別CPU全float一致の未確認事項も保持する。

## 次の試験

[次の固定比較520カード](next_comparison_spec.json)は準備済み、未解除・未POST。
まずB26青＋保護H4/C0/A25/BM両色で作動/資源を確認し、全保持/全診断/全性能/再試行/付帯原票/最終ZIPの予算を再計算する。
その後、診断と重複しない20seed赤青の主80→主通過時のみ保護80、両方通過時だけ別50seedの独立360。
正の2SE/片側t p<=.025・保護条件・全原票/error0を固定し、不通過なら未開始段階を止める。
全研究の過去仮説を含む誤判定率5%を保証する設計ではなく、seed照合も既知の計画/台帳/CSVの範囲。
次の本試験の相手別資源と接続は未確認。今回の4戦から自動で採用しない。

全controller/watch/SSE/無応答検出/caffeinate/attentionは終了、実行中/回収待ち/稼働予約0。
既定余白と今回POST/SSE等込み全保持は保守的に2,937,019,484 bytes＝2.7353GiB/5GiB。
新GPU/追加学習/Mac ML Ray/SIGNATE投稿0、現行ready上書き0。

[完了票](completion.json) / [候補ZIP対応](package.json) / [最初のNN照合](first_inference_check.json) / [保持容量](capacity_final.json)
