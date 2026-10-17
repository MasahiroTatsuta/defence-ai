# GPU本学習の全回収・独立照合（2026-10-17）

**defence-ai270 v1/kernel139168388はcomplete。新疎通8戦＋本学習220戦を完了し、全原本の照合に合格。**
実装ffec3e07、実行固定51ac5084、起動記録41540ed1。
同セッションで起動→30秒GET監視→終了→全回収→回収器補正→独立検査まで継続した。
学習のエラー/再実行は0。旧回収器の誤判定2件は下記の通り原本を保持して修正した。
監視44877/caffeinate44878は終了、GPU予約0・実行中/回収待ち0。Macの常時稼働は不要。

## 学習と確定重み

同じT4 UUID `7c1de53c-2a94-34c0-683e-43219a4e78ef`で、A/Bをそれぞれ元L50/C0から新規開始した。
NN/Agent/報酬R0/全train_argsとseedは事前計画のまま。optimizer/replayは両群でfresh。
CPU生成actorは各2、1thread、CUDA不可、C0全315テンソル一致を確認。

|群|学習相手|完走|総更新|選択した保存更新|epoch|保存完了時刻（開始後）|終了待ち|
|---|---|---:|---:|---:|---:|---:|---:|
|A|従来のInitial/自己コピー生成|107|13,999|13,929|25|10,746.240884秒|97.852546秒|
|B|固定H4/固定L50の4カード反復|113|13,648|13,125|26|10,387.680358秒|70.190917秒|

各群の学習時計は10800秒、終了待ちは300秒以内。全27,647更新の開始時刻と220 rollout要求を照合した。
発行220＝完走220、replay A428/B452＝各4×完走、非学習側の混入0。
共通107 indexのシナリオと初期物理SHAが全一致。AのInitial赤21/青17、自己コピー赤32/青37。
BはH4赤28/青29、固定L50赤28/青28で、発行順とseed・赤青を全照合した。

期限内に原子的保存が完了した最大更新のcheckpointを、得点を用いずに両群一括固定した。
保存後にも学習更新が進むため、総更新数と確定重みの更新数は異なる。
Bは最後の保存が終了約412秒前。終了後の状態や別checkpointへ交換しない。
両重みの315キー/型/形状・有限値/初期値からの変更・strict CPU loadを**Kaggle上**で確認した。
Macではtorch/NumPy/Ray/native/pickleをロードしていない。

- A: [A_Learner-25.pth](../../checkpoints/2026-10-17_gpu-pool-main/A_Learner-25.pth)、4,360,524 bytes。
  SHA `193ea98c69ee80ce6528a96cb160d5a2ab59a16e676112772b9ca7c2447203bc`。
- B: [B_Learner-26.pth](../../checkpoints/2026-10-17_gpu-pool-main/B_Learner-26.pth)、4,360,524 bytes。
  SHA `94c8437631cb7d545653b844ec237757de614652c1cb79e12246854a75bcb7e9`。

作業コピーはcheckpoints配下でGit対象外。正本はKaggle270 v1 Outputとローカルの不変回収原本。
[重みの対応表](weights_manifest.json) / [全集計](completion.json) / [回収票](recovery_report.json)。
Aの正ID過去コピーの出現は0（population開始1000試合に未到達）。
正IDは実Torch/ModelWrapperと実Worker.load_weightの4ケースで検査した範囲で、実Ray通信での正ID選出まで確認したとはしない。

## 全回収・検査の範囲

Notebook処理22,829.815941秒＝6時間20分29.8秒。
新疎通は679.143922秒＝11分19.1秒、A/B各4試合/32更新、共通物理4対一致。
数値故障注入10件、有効logitのNaN/+inf/不正-inf拒否3件、正規maskの-inf許容、健康な更新の一致、実Torch cache4ケースを確認。
全228試合は学習/動作検査で、固定重みの性能標本には加えない。

API出力**1,756件/130,352,952 bytes**とAPI5記録を回収。
全**1,761原本/131,084,572 bytes**をSHA/size/実4セル/保存版/Private/T4/image/Input v1/環境と照合した。
別途archive_inventory.json 304,388 bytesを保持し、そのSHAは
`3c4a93128e615f3f41b2cbc61c909a589e6cd00d281859a212583c68e8616248`。
実HandyRL変更4件を元Notebook payloadから独立再生成し、実変更後bytesと一致。
C0/H4計18ファイル、元NN/Agent/報酬R0、全train_args、中央seed/初期状態/学習側限定replay、両保存証明を再照合した。
完了後の最新GETでも270 v1/実コード/環境/Inputの一致とcompleteを確認した。

生成時には全rollout blockを監査。再展開して再監査した保持blockはmain A336/B131、smoke A146/B75。
保存規則に従いmain A3657/B2052のtensor cacheをpruneしたが、全episode JSON/原票/metrics/SHA/監査票/エラー/故障束は保持。
**prune済みtensor blobは回収後に独立再展開できず、固定生成監査票とハッシュで検査する範囲。**
原票や故障束を削除して容量へ合わせていない。Notebook出力は約124.3MiB、1GiB上限内。

## 回収器だけの補正

全出力取得後、旧watchは`storage policy changed`で停止した。旧watch_state/traceback/原本/sourceは保存した。
保存規則JSONはsourceでは宣言順、payload builderではsort_keys=Trueのため、内容が完全一致してもraw SHAが異なっていた。
source SHA `8ed7b53eccecb3abed8bc28326bd1f3b085590e9ab41812adc58a4f8e61deb62`、
payload/実原本SHA `e603ee69e9c014bf2c062ebe9c06c0cbe6cdce3639572158c9f5c89fba15d5d5`。
補正版は元source SHA・JSON内容一致・提出済みpayloadのSHA・nativeファイルとpayloadのbytes完全一致を全て要求する。

加えてsmoke Aの時計差が1800.0000000000002秒だったため、丸め差だけをIEEE浮動小数点のULP内で許容する検査へ修正した。
実際のstep/rollout開始期限、保存期限、3時間/300秒/minimumの判定は緩めていない。
JSON内容/bytesの改変、1マイクロ秒以上の時計変更、NaN/infを拒否する実原票の回帰2群に合格。
[修正根拠と旧失敗](repair_evidence.json) / [検査票](verification.json) / [独立監査](audit.json)。
学習側ソース・Notebook・原本・条件は変更せず、GPU再実行0。
元CLIのrecoverは旧判定を含むため、再監査は本dirの`audit.py`を使う。
main/job01/recovery_report.jsonにも同じ合格票を保存した。

## GPU枠と次工程

GPU累計使用25,831.145秒＝約7時間10分31秒、8時間上限内。今回増分22,848.414秒。
予約0、週の残り約22.82時間。前回分を含む疎通合計1440.174698秒も30分枠内。
監視/実行/回収待ち0、追加GPU学習や提出は行っていない。

**強さの改善は未測定。** 次は固定したC0/A/BのCPU18疎通（3重み×H4/固定L50/BM×赤青）で、
初回読込み込み3秒/7.5GiB/CPU4/オフラインを検査する。
その合格後だけ事前計画の270探索→660独立追試へ進む。CPU結果を見てcheckpointを交換しない。
現在のH4/L50提出ZIPと2選択は保持する。
