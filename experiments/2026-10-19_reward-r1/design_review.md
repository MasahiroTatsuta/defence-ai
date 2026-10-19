# R0/R1実装と公平比較の確認（2026-10-19）

事前設計は [seminar-gap-review/design.md](../2026-10-19_seminar-gap-review/design.md) と同じ。元の設計・1770カード・seed・採否境界を書き換えない。今回の変更前は `1e3e3b0d`、実装範囲の保存は `8e47b296`。回収原本・Agent・重み・ZIPは保持。

## 切り分ける内容

学習方策へ渡すadvantageはR0が `0 + A_value + A_return`、R1が `0 + A_value`。R0では元と同じPythonのsumと演算順を使う。`0 * A_return` で除外しない。両群でreturn側も有限性を検査し、非有限値や模倣データは停止する。

変更はGPU270保存版の実train.pyに対する1つの右辺と、疎通時だけのbatch保存呼出し。配布版train.pyを基準としない。両Critic、TD/UPGO、clipped rho、entropy、Adam、勾配clip、優先replayの計算式とその入力は保持する。R1でもreturn Criticの共有特徴とreplay優先度に報酬側の影響が残る。完全な勝敗報酬のみの学習ではない。同じ状態・batchでのCritic/priority一致を検査する設計であり、異なる方策を学習した後も勾配やpriorityの数列が一致するという意味ではない。

## 実装で解消した交絡

1. **相手選択**：実PoolMatchMakerは内部 `pool.arm == 'B'` のとき固定H4/C0を使う。R0/R1へ改名すると元のA方式へ戻る。両群の内部名をBに保持し、群名はディレクトリと係数で識別する。実setAgentをstub環境で実行し、H4青→H4赤→固定C0青→固定C0赤の4周期を両群で確認した。固定C0のコード上の名前はFrozenL50。
2. **replay乱数**：実ReplayBufferはPython randomでsampleするがconstructorでseedを設定していなかった。両群共通でconstructorにPython/NumPy seedを追加した。過去B26と今回R0の差を「係数だけ」とは呼ばない。今回のR0対R1の差分だけが係数と出力先になる。
3. **初期状態**：元Bのfresh optimizer/replay・strict C0ロード・ready barrierを保持する。疎通重みから本学習へ再開しない。
4. **診断の転送**：batch保存先は旧launcherがRay actorへ転送する `POOL_*` 環境変数を使う。mainの設定では保存を禁止し、疎通だけ最初のbatchをatomic保存する。Tiny故障注入中は保存を無効にする。失敗原票とlockを上書きしない。

## 事前に固定した乱数・順序

| 用途 | 中央scenario seed | 発行上限 | replay seed |
|---|---:|---:|---:|
| GPU疎通・両群共通 | 26111000〜26111003 | 各4 | 26115001 |
| GPU本学習・両群共通 | 26120000〜26122047 | 各2048 | 26124001 |

初回はR0→R1。learnerは元のrelease barrierで中央seedにPython/NumPy/torchを設定する。workerは元のworker seedと各episodeの中央seed設定を維持する。CPU予約26110100〜26110190、旧GPU270の26101900〜26103947と重複しない。今回のseed値は既存記録の検索でも未使用を確認した。

Gymのsampleはゼロpaddingテンプレートの形・dtype取得に使い、値はzeros_likeで捨てるため変更しない。非同期のepisode到着順、replayに入った内容、更新数まで同じになる保証はない。学習時間は同じT4 UUIDで各10800秒、準備・疎通・終了込み8時間、drain各300秒を維持。出現相手・陣営・発行/完走数・更新数・保存時刻を回収する。GPUの保存容量制御は元実装の1GiBを保持（CPU比較の全体5GiBと区別）。独立再学習で手法の再現性まで主張する場合は、逆順・別training RNGの追加計画が必要で、今回の固定候補CPU追試とは別。

## 固定batch・疎通検査

`prepare.py` はGPU270のinventory/75 runtimeファイルとbindingをSHA照合して復元し、別payloadにだけpatchする。両群の設定を正規化すると、係数とsave_dir以外は一致する。1 GPUでModelWrapperを使う実Trainerの構造も保持する。

`gpu_verify.py` は実疎通batch、hidden、重み、optimizer、Python/NumPy/torch/CUDA RNGを復元し、元compute_lossと変更後compute_lossを同じ環境で比較する。Rayは起動しない。元のcompose_lossesとcompute_lossだけをASTで抽出し、実forward_prediction/compute_targetを呼ぶ。以下を実GPUで要求する。

- 元実装とα=1の損失、勾配、clip、Adam後重み/状態、targets、priority、RNGが厳密一致。
- α=0でも両Critic損失と勾配、targets、priority、entropy、入力batch/hiddenが一致し、方策損失がvalue側だけになる。
- NaNのreturn advantageを両群で拒否。有効要素数、advantageのRMS/符号不一致数、方策の両経路の勾配norm/内積/cosを記録する。符号不一致だけを勾配対立と同一視しない。cosが負でも1batchの診断で、αや採否境界を後から選ばない。

`run_smoke.py` は両群で同じ実CUDAの故障注入・有効行動/-inf・weight cache検査→各4完走/32更新→固定batch検査を順番に行い、全T4 UUID一致を確認する。本学習は起動しない。正常batchのcapture自体のGPU中立性を含め、nativeの成功は**まだ未確認**。ローカル検査はstdlib/stub/ASTだけであり、実tensorの損失・勾配・native動作を保証しない。

## CPU比較の境界

`compare_scores.py` は既定カードの完全一致を要求し、seedごとにH4/C0×赤青の差を平均してSEを求める。4機や通常/詳細の二重計数をしない。探索は主240→通過後のみ保留240＋BM30、追試は別50seedの600→600＋60。R1−R0とR1−C0の主混合が正の2SE以上かつSE>0、主R1−R0相手別非負、相手×色に負2SEなし。保留混合は両差とも非負、保留相手別/色別とBMに負2SEなし。SE0を通過へ変換しない。欠損・追加・重複・エラー・NaN・3秒/7.5GiB超過は例外で止める。R0/A25/B26への勝者差替えはしない。

入力JSONにはstage/seed/opponent/color/variant、score、error=false、verified/offline/cold=true、action_max_seconds、peak_rss_gib、artifact_sha256が必要。これは**集計器の入力契約**で、verified=trueを書くだけでAPI監査を代替できない。元回収器への接続、CPU環境/初期物理/重み固定の独立監査、旧274を追認しない新計時ゲート、24疎通は次段階。探索24h/追試48h・各試合1800秒・初回回収後最大5Notebook・出力5GiB/空き10GiBは維持。

本学習checkpointは期限までにatomic保存完了した最大更新の1本を選び、各16完走/1000保存更新/3epoch以上・全相手陣営・有限・strict CPU loadを要求する。今回のmain設定は作成するが、8時間上限・両群同UUID・成功疎通の全回収・checkpoint選択をまとめる新版の実行/回収器はまだ接続していない。その接続とlive quota/image/Input確認前にmainを起動しない。
