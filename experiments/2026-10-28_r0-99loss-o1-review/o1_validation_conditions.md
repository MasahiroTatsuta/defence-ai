# O1の検証条件と再開前の未充足事項

本票は条件整理であり起動許可票ではない。旧O1 STOP_NEW_POSTS.jsonを保持し、既存の全工程契約を緩めない。
99敗診断はO1の性能証明でも、公開参加者の原因同定でもない。現在の選択は固定R0。

## 研究の問いと変更する唯一の要因

同じR0 e30/update13855から、Ctrainは旧binary outcome（勝+1/敗−1/分0）、
O1は実Managerで検証した公式SのU=2S−1を終局value教師値へ接続する。
無学習R0とも比較し、追加学習一般の効果と教師値方式の効果を分ける。

密報酬actor_return_weight=1、return gamma=.997、value側gamma=1、record_hidden_in=false、
burn-in16/forward64/batch4、観測/NN/射撃表/相手H4・固定C0/optimizer規則を維持する。
両群fresh optimizer/replay、初期重みSHA c4bf2f5d791814fd50f697bad49e3bee3588fcfd690ae33cfa547533d6de6b14。
O1に相手混合Pmix・護衛への新入力・手書き迎撃・hidden設定変更を混ぜない。
Uは連続値になるためvalueとdense returnのadvantageの相対尺度も変わり得る。
それ自体を隠す正規化や追加係数調整は行わず、値と勾配を記録する。

## G0：実行安全条件（現在は不通過）

- キュー中/POST受付不明/実行中の全ローカル要求を、request原本のGPU設定・kernel/版・POST lockで台帳化する。
  所有一覧のversion0/enableGpu=false、quota予約0を未投入/CPU/消費0と扱わない。
- 終端未確認、または終端だがGPU消費精算が未確認の版には最大leaseを残す。
  API予約との重複を除けるのは、同一実行への帰属を確認できる場合だけ。
  帰属不明の外部GPU予約は追加で確保する。曖昧なら過小見積りせず拒否する。
- 確定消費＋未精算/未終端版の保守上界＋新POST＋全未開始工程を全8h内へ先予約する。
  アクティブ版の既消費を厳密に分離できなければfull leaseで過大計上してよいが、除外しない。
- 全旧版は終端・全回収済み。前回API申告の消費791.355秒も研究総額へ含める。
  この古い票で現在の利用可能GPU枠を認定せず、起動前にlive quota/枠/Input版を照合する。
- 旧本学習lease25200秒を保つ机上残額は2808.645秒（28800−791.355−25200）。
  これは新疎通等へ使える上限であり、完走保証ではない。各3hや各4完走/32実更新を削って合わせない。
  収まらなければ起動しない。quota更新で旧消費を帳消しにしない。
- 承認10GiB、旧原票込み全工程予約9.047465GiB、メタ64MiB、GPU普通/再試行各1GiB、
  既CPU再試行80/128MiB・全下流予算・空き余白を最新保持量で再検査する。

必要な回帰：一覧GPU=falseかつ予約0でも未終端ローカルGPU要求を計数する、POST応答timeout、
再POSTと旧版の並存、終端だが未回収/未精算、外部予約、quota更新、同じ版の重複台帳を検査する。
STOPは修正・回帰・再予約票が揃う前に解除しない。現在これらの修正は未実施。

## G1：環境/配置/入力の検査（現在は不通過）

環境検査helperを **入力RUNTIME、出力OUT、配布DIST** の明示した引数に分ける。
distribution.json/binding.jsonはSHA検査済み一時RUNTIMEから読み、pip_check/environment等はOUTへ書く。
前回のOUT/distribution.json欠損で止まるコードと保存版は上書きしない。新Source Input/版/SHAへ固定する。

必要な軽量回帰：空OUTと正しいRUNTIMEで読める、OUTへのソース複製なし、manifest欠損/改変を拒否、
実際の生成Notebookセルが正しい引数を渡す。構文検査だけで合格としない。
その後だけKaggleで指定Python3.10/torch2.7.0/Ray2.46.0等・wheel全SHA・FREE_VECTOR・
T4を1台だけ可視化・CUDA backward・初期315tensor有限/strict一致を実測する。
Ctrain/O1の組のGPU UUIDを一致させる。別Notebook間で同じUUIDを指定できるとは仮定しない。

## G2：計測と教師値の不変条件

既合格の通常/計測4対8診断は、原票・ソースSHA・重み・環境・adapter一致を照合して継承する。
再実行して標本へ足さない。関連する実行経路が変わる場合は、継承できる範囲を明示して必要な中立性を再設計する。

元Generatorを1回だけ実行し、元episode/legacy outcome/manager score/momentを保持する。
全10Fighter（護衛・死亡機を含む）の初期/残弾とHitからSを再計算する。
manager scoreや勝敗件数からSを代用せず、欠損/失敗/未知終了理由を0や引分へ変換しない。
Ctrainは元教師値を維持し、O1はoutcomeだけ変更する。密報酬/return/行動/NN/RNG/MatchMaker結果に介入しない。
Replayerで学習4機だけへ正しい教師値を渡す。4機を独立4試合とは数えない。

## G3：実GPU固定batch（未達、前回は環境検査前後で停止）

二種類を区別して検査する。

1. 実Trainerの最初のsampled batch：episode/replay ordinal/player/モデル世代の対応を確認し、
   原batchから元loss/gradient/clip/Adam更新を復元できることを要求する。
   現準備コードは実sampled batchの教師値対応を確認するが、loss一致比較は再構成終局windowで行う。
   この差を報告に残し、sampled batch自体の旧control一致検査を実装対象に含める。
2. 疎通の実4episodeから作る固定終局window：同一重み/optimizer/hidden/NN入力/RNGの下で
   CtrainとO1の教師値だけを変え、意図したvalue目標とadvantageの差を確認する。

両方に元Trainerと同式のNumPy→torch変換を適用する。旧変換欠落版は未到達のまま保持する。
旧control vs互換分岐は損失・全勾配・Adam更新・RNGを0許容で一致させる。
O1ではNN予測/hidden/RNG・密報酬return target/loss/その勾配・entropyが一致し、
value側のtarget/advantageとその合成に必要な経路だけが変わることを要求する。
value側優先度や総勾配は教師値変更で変わり得るため、一律不変とは要求しない。
両群ともactor advantageがvalue+returnであることを確認する。

実終局windowに加え、元実episodeの短い末尾windowから自然に生じるpaddingを検査する。
valueの差を許すのは教師値と終局後paddingのみ、実観測区間の元valueや前側ゼロpaddingを変えない。
非終局windowの期待値は凍結したtarget計算式から求め、「Uが変われば常に全stepが変わる」と仮定しない。
欠損/NaN/+infを拒否し、合法なmask−infと区別する。全引分などで差が出ないケースを非自明差の成功に変換しない。
都合のよいseedを探し直さず、必要な追加fixtureは元原票/予算を固定してから別途用意する。

## G4：両群GPU疎通と全回収

同じ中央カード/seed/初期R0から、各4episode完走・各32回以上の実optimizer更新、
各16独立player replay、CPU actor/1thread、非学習相手不変、optimizer/replay freshを要求する。
失敗/途中episode/再POST重複を完走へ加算しない。全重み有限・strict CPU再ロード・終了/drainを検査する。
元probe/teacher receipt/episode/全moment/固定batch原本/環境・入力参照票を保持する。
保存版metadata/4セル/Source Input/全API出力inventory/SHAと独立検査が通ってから本学習を解放する。
無応答300秒は同条件再POSTを検討し、G0の全旧版込み予算/枠を満たさなければ理由を保存して旧版回収を続ける。
API runningやポーリング成功で応答タイマーを戻さない。通常監視はスクリプト、モデル通知は状態変化だけ。

## G5：本学習と採否（既契約を維持、未開始）

各10800秒、同じGPU上のCtrain/O1、fresh R0初期状態。疎通重みで本学習をwarm startしない。
期限内に保存完了した最大更新の原子的checkpointを選び、Public/CPU最高値で選ばない。
各最低16完走/1000更新/epoch3と正常終了を要求し、未満なら性能比較を開始しない。

R0/Ctrain/O1×H4/C0/A25/B26/BenchMark×赤青の資源30診断後、
探索240→独立追試540（計780、最大12戦/job・5並列）を既定段階で行う。
各段階の初回完全3者組の全回収後だけ後続を解放する。探索24h/追試48hを維持する。
O1−CtrainとO1−R0の両方で正の2seedSE以上・改善片側p<=.025、相手/陣営保護を満たす。
今回の99敗を性能用seedの追加/選択/独立追試に転用せず、学習replay/教師データへも投入しない。
護衛喪失、発射/命中、距離、value/return勾配は診断として追跡し、採否閾値を事後追加・削除しない。
採用候補だけを実ZIP CPU/offline7戦・3秒/7.5GiB・cold・64MB未満へ進める。
別training seedでの学習法再現は、この評価seed追試とは別に残る。

## 今回の診断からO1へ課す解釈上の条件

99敗は全て護衛への命中で、57敗は射撃済みの発射機からの攻撃だった。
これは終局教師値の不具合の証明ではない。O1は位置取りや入力の不足を直接直す変更でもない。
護衛への致命弾が見えた時点での反応だけを改善すれば勝てるとは仮定せず、
O1が元R0の勝利311件で得ていた強さを保つかを、未使用評価seedの両対照/保護条件で検証する。
既存診断結果はO1本学習の採用根拠を先取りしない。Pmixへの入替えを今回の敗戦集計だけで決定しない。
