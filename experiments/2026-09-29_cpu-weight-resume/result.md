# CPU発射記録の修正と残り99戦の再開準備（2026-09-29）

**同日revision 3追記**: defence-ai9保存版1は準備Inputの誤選択で対戦前に停止。
[回収・選択処理の修正](input_error_result.md)。既存defence-ai9へ再インポート、Input3点はそのまま。
以下の発射記録/再開処理は維持し、実Kaggleでの確認は再実行待ち。

回収・原因の根拠は [前回のエラー回収](../2026-09-29_cpu-weight-comparison/error_result.md)。
変更前は01cead5へ保存。固定の提出候補・モデル・戦術・制限は維持し、診断記録と再開処理を変更した。
**Kaggleでの修正確認は未実施。先頭の失敗カード再対戦が確認ゲートになる。**

## 実装

- trace_ioは発射済み判定を公開メンバーhasLaunchedへ変更。破壊後に観測dictから消えた発射時刻はlaunchedT.toTT().valueで取得する。
  生存中の観測値は従来通り。取得は読取りのみ、Policy入力や行動・乱数を変更しない。
  canonicalization_version=2を維持し、ログの発射記録方式をmissile_recording_version=2で識別する。
- check_outputsの残弾消費と記録発射数の等号検査は維持し、不一致時に陣営/消費数/記録数を例外へ表示する。
- 前回Outputの574ファイル（生成pyc12件は除外）を固定SHAで検査。33戦の結果/全ログと11組の初期条件を再検査後にコピーする。
  前回summaryのfailed/error=1をresume_source_summaryに保存し、新規実行のerrorと区別する。
- 失敗した34戦目の原本はprevious_failed_matchへ分離。最初の再対戦で初期条件・全行動・機体状態・判断・勝敗を照合する。
  旧ログにあったミサイル記録も一致を要求し、追加記録は破壊済みのみを許容する。
  新しく識別された発射はBlue/BlueF1/Missile1の1発、218〜219秒に発射、219秒に破壊済みであることを要求する。
  一致しなければ以後の対戦へ進めない。失敗原本を正常結果へ置き換えて再解釈しない。
- 再実行した34戦目を含む新規99戦＋引継ぎ33戦＝元の132戦。疎通12戦を除く120戦で元の統計を行う。
  候補・seed・順序・制限・採否条件は変更しない。完全性検査・独立追試必須の扱いも維持する。

## 実行

[手順](plan.md) / [Notebook](../../kaggle_nb/notebooks/cpu_weight_resume.ipynb) / [貼付4セル](../../kaggle_nb/notebooks/cpu_weight_resume_cells.md)。
新規defence-ai9推奨、CPU・Internet Off。
Inputは前回の3重みDataset＋defence-ai4保存版2 Output＋defence-ai8保存版2 Output。
ZIP/Datasetの作り直し不要。新しいSave & Run All、目安6〜8時間・上限8時間。
前回の全132戦5〜7時間という見積りを訂正する。時間不足なら未完了として保持し、短縮して採用判定しない。

## 軽量検証と未確認事項

**軽量検証成功**。検証コマンド: `.venv/bin/python experiments/2026-09-29_cpu-weight-resume/verify_local.py`。

- 実Recorder.snapshotを、破壊後に観測dictを消すAssetの代用で実行。旧処理の欠落、新処理の記録、生存中の値一致、未発射弾の除外、乱数不変を検査。
- 実34戦目ログで旧検査の失敗を再現。破壊済み1発を仮想注入したテストログで残弾検査と再現確認が通ることを検査。
  この仮想ログを実測や原本修復に使わず、一時ディレクトリで破棄する。勝敗/判断が変わるコピーは拒否する。
- 前回Outputを模したInputで実33戦・11組を再検査。4セル/新規99戦を対戦部分だけ代用して実行し、合計132戦・重複なし・元failed保持を検査。
- Input改変、再対戦失敗、再現不一致、予算不足、helper改変の停止と未完了結果保存を検査。
- Notebook/貼付セル・固定ZIP/入力ZIP・文書参照を照合する。

実torch/Ray/ASRC/TensorFlowはローカル未起動。破壊後の公開メンバー取得と、元実行と同じ挙動の実確認はKaggleで行う。
GPU学習のNaN診断とは別の記録不具合であり、GPU学習原因の解消や新モデルの性能改善とは扱わない。
