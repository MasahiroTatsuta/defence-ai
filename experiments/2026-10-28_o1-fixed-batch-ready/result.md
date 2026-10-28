# O1固定batch検査の整備・疎通準備（2026-10-28）

固定batch検査v2と未公開の新Input候補を作成し、軽量68件に合格した。
実GPUの合格・疎通完了・性能改善は未確認。Kaggle照会/POST/新対戦/学習は0。
`2026-10-28_o1-through-zip/STOP_NEW_POSTS.json`を保持し、起動可能判定はfalse。
変更前の保存点は01e8ac50。

## 検査の変更

従来はTrainerの最初のsampled batchの教師値をreplay行と照合していたが、
原版/Ctrainの損失・勾配・Adam更新比較には終局batchを代入していた。
今回は元batchを保持して先に全結果を比較し、次の2種類を追加で検査する。

| 検査入力 | 内容 | 検査するもの |
|---|---|---|
| 実Trainerの最初のbatch | 捕捉した元batchそのもの | 原版/Ctrain係数1の出力・全損失・勾配・clip・更新後モデル/Adam・RNGの完全一致 |
| 実終局window | replay到着順で各実生成の最初のplayer、4試合 | 原版/Ctrain完全一致、Ctrain/O1の予測・密報酬target/損失/勾配・RNG一致と有効actor行のvalue advantage差分 |
| 前後padding付き終局window | 同じ4試合の末尾8実moment、前16/後56padding | 上と同じ比較、実moment value不変・前paddingゼロ・後paddingが各群の教師値そのもの |

末尾8実momentの検査windowは、実batcherのpadding分岐を通すための診断入力。
Trainerのsampling、replay、実episode、学習設定を変更しない。burn-in16/forward64/batch4を維持。
公式probeを再検証し、全moment原本のSHA/bytesと教師値のfloat32 tensorを照合する。
差分許可はoutcomeと終局後value paddingだけ。観測・行動・reward・return・mask等は完全一致を要求する。
全4試合で有効actor行のvalue advantage差を示せない場合は不合格。seed追加や条件緩和をしない。

固定batchの合格票を`o1-fixed-batch-v2`とし、sampled/終局/paddingの検査旗と
両windowの原票参照を必須化。実行側run_nativeとAPI全回収後のhost側launchの両方へ接続した。
旧形式のpassed票や一部検査だけの票を拒否する。
検査用の一時モデル/Adam更新は捕捉した状態の複製で行い、学習済みモデルへ戻さない。

## 配布候補と確認結果

- `source_reference.json` / `bundles/o1_learning_sources.zip`：100 member。
  前回の環境修正版からgpu_verify.py/terminal_batch.py/run_native.pyの3件変更、97件不変。
  環境manifest修正を継承し、train/ReplayBuffer/Generator/Agent/モデル/設定を保持。
- Notebookプレビューはsources/smoke/main各4セル、全12セルと全PythonソースをPython3.10構文で検査。
  未割当のプレビューで、Input公開版/実行枠を指定した起動物ではない。
- 新規16件＋GPU予約28件＋環境パス10件＋起動制御9件＋教師値接続5件＝68件合格。
  NumPy→torch境界2箇所、元batch非置換、両側の回収ゲートも静的検査。
  純粋関数/スタブによる検査であり、MacでNN/Torch forward/Ray/ASRCを実行していない。
- 旧453/454/455/456の46原票とinventory SHAを再照合し一致。
  旧Input・旧チェック票・提出ready ZIPは上書きしない。
- 初回未公開候補は`../2026-10-28_o1-fixed-batch-draft/`に保持。
  有効actor行に限定する追加確認を反映した本候補を優先する。

## 予算と次回の疎通

過去quotaの読取専用再計算では、既消費791.355秒＋新疎通予約2808秒＋後続本学習25200秒
＝28799.355秒/28800秒。これはライブGPU枠の確認・起動承認ではない。
固定batch比較は従来の3回から8回の一時更新/群へ増える。
検査subprocess上限300秒/群、全工程8h、保持10GiB/保守予約9.047465GiBは拡大しない。
新検査の実GPU所要時間が既定枠に収まることは未確認。時間不足やエラーは不合格として原本を回収し、
4完走32更新や後続の各3時間を短縮して通過させない。

次回は次の順に進める。

1. 新候補の全SHAとhost制御/新チェック票の整合を確定し、Inputの公開版・Dataset版・実行枠と
   ライブquota/ローカル最大予約/保持容量を確認する。旧チェック票を流用しない。
2. STOP維持理由と再開条件を確認したうえで、検証済み候補の公開・起動へ進む。
   今回はSTOP解除もInput公開も実施していない。
3. Ctrain/O1各4完走・32実更新以上、同GPU、全3種類のnative固定batch検査を確認。
   全API出力回収と独立検査に合格してから本学習ゲートを開く。
4. GPU疎通後も性能改善とは扱わず、既定の本学習・CPU比較・採否条件を維持する。

監視は既存低負荷スクリプトへ任せ、モデルへの通知を完了・新エラー・要対応の変化に絞る。
今回は実行/監視の稼働なし。次回夜間作業はmediumを推奨し、設定を変更したとは扱わない。
