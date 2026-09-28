# H4混合GPU疎通・保存版4の回収完了（2026-09-28）

**両陣営の接続試験と2 epochのGPU学習が正常終了。前回停止した学習プロセスのH4登録を実環境で確認した。**
今回は接続・更新の検査で、強さの改善や提出条件への適合を確定するものではない。
この疎通Notebookを再実行する必要はない。次は同じ出発重み・同じGPU時間の対照学習とCPU独立評価を準備する。

## 実行と実測

対象はmasahirotatsuta/defence-ai6保存版4、revision 3。
実行IDはgpu_h4_smoke_20260928T081439Z_529746。実行前状態を36dae11へ保存した。
GPU T4・Internet On、torch2.7.0・Ray2.46.0。環境チェック、pip check成功。

| 項目 | 結果 |
|---|---:|
| 全体時間（summary計測） | 1,982.623秒＝33分2.623秒 |
| 接続試験 | Blue/Red各1試合、計2試合完走 |
| 元H4 Policyとの照合 | 全1,646行動一致 |
| 学習epoch | 2 |
| optimizer更新 | 2,018回 |
| 記録されたloss | 12点すべて有限 |
| 学習試合 | 14試合（H4 6、Initial 3、自己対戦5） |
| 学習データ検査 | 全14試合・9,049 step、学習対象Learner4機以外を除外 |
| H4登録 | Learner/Worker2個の計3プロセスで成功 |
| 学習・対戦の致命的エラー | 0 |

学習14戦に接続2試合を加えた計16試合を完走した。
両陣営接続試験のseed・step・行動数・結果・初期対戦カードは保存版3と一致（実時間を除く）。
前回の手動登録経路から環境生成時の登録へ変更しても、接続試験の記録は維持された。

## 独立照合と重み

fetch_kernel.pyでNotebookとOutputを取得し、recover_complete.pyで検査・保管した。
原本summaryはpassed_pending_recoveryのまま保持し、別のanalysis/recovery記録をrecovered_passedとした。
実Notebook4セル、全57ソース、固定配布manifest、学習設定、初期重みを照合。
TensorBoardの更新数/loss、CSVの14連番、全episode_auditの相手・陣営・stepを独立集計した。
training.logとactor stdout/stderrに致命的例外なし、raylet.errは空。

Kaggle側で開始時Learner-0と初期Learner-50の全テンソル一致、更新後の有限値・重み変化・CPUロードに成功。
ローカルではtorchを起動せず、ZIP内の315個の格納ブロックが初期重みとLearner-0で一致することも確認。
最終重みでは273ブロックが変化し、Learner-latestの格納bytesはLearner-2と一致した。
これはKaggle上のCPUロード検査を補強する照合で、ローカルで提出互換性を検証した意味ではない。

今回の最終重みは、**Learner-50から追加2 epoch学習したLearner-2**。番号は新しい実行で付け直されるため、旧短時間学習のLearner-2と混同しない。

- SHA256: `22e207b053ac7f38b0a89834ad987cd287ecdaf4f9cd03383aa69c9417603630`
- [最終重み](../../checkpoints/2026-09-28_h4-gpu-smoke/gpu_h4_smoke_20260928T081439Z_529746/training/20260928082414/policies/checkpoints/Learner-2.pth)
- [回収原本と台帳](recovered/gpu_h4_smoke_20260928T081439Z_529746/recovery.json)
- [独立集計](recovered/gpu_h4_smoke_20260928T081439Z_529746/analysis.json)

初期/プール/更新重み7ファイルを含む133原本のSHAとローカル保管先を台帳へ保存。
重みはcheckpoints/以下に保管しGit対象外。原本の保存版4 Outputにも残っている。
APIトークン・署名付きURLは記録へ含めない。既存の提出ZIPとDesktopコピーは変更していない。

## 警告と限界

`evaluation stats = Nan (0)` は別枠の評価試合が0件である表示。学習loss/重みの非有限値ではなく、性能評価の成功にも読み替えない。
LSTMの1層に対するdropout設定警告は継続。今回の修正でモデル構造を変えず、別比較の対象として残す。
Ray起動時に一時的な接続再試行の情報ログがあるが、3プロセスの登録・全14戦・2 epoch・正常終了を確認。

学習中は重みと探索行動が変わり、相手構成も疎通用である。この14戦の勝敗・スコアで最終重みの強さを判定しない。
既存のCPU独立160戦や過去のH4成績とも合算しない。提出CPU3秒/7.5 GiB/オフラインと初回時間安定性は未検証。
基準モデル・提出候補は引き続き固定Learner-50を維持する。

## 次の作業

1. 元のLearner-50から、H4混合と既存相手構成の2条件を同GPU時間で追加学習する比較Notebookを準備する。
   今回の疎通重みを片方だけの出発点にはしない。報酬/モデル/観測/行動表/更新条件を揃える。
2. 疎通専用の先頭6カードを性能比較条件から分離し、陣営配分・乱数・学習時間・保存重みの選び方を事前固定する。
   同時間でも生成試合数は変わり得るため、更新数と相手別試合数も記録する。
3. 追加学習2条件と固定Learner-50を、未使用seed・赤青でH4/BenchMark相手にCPU評価する。
   平均スコアとSE、エラー数で判断する。新しい重みの提出制限検査も必要。

比較用の新Notebookは未作成、長時間学習は未開始。時間配分と実行時GPU枠の確認は次の準備に含める。
