# defence-ai7保存版1の回収（2026-09-29）

**対照Aは正常終了、H4混合BはNaNによる学習スレッド停止後に時間切れ。比較全体は未完了。**
Aの結果とBの途中重みを保存した。今回の学習中の勝敗やBの途中重みで性能採否を判断しない。
修正版Notebookは未作成。次は数値異常の発生箇所の記録と、スレッド異常を親処理へ伝える修正を準備する。
現在の長時間Notebookをそのまま再実行する段階ではない。

変更前を`5da31ed`へ保存。回収は`fetch_kernel.py`、独立照合は[recover_run.py](recover_run.py)。
実行IDは`gpu_h4_compare_20260928T115539Z_e085a7`、revision 1、T4・Internet On。
summaryの全体時間は23,538.485秒（6時間32分18.485秒）。
APIのlastRunTimeは9月26日という古い値だったため、保存版番号・実行ID・実Notebook・内容/SHAで今回の出力を特定した。

## 学習の実績

| 項目 | A_control（既存相手） | B_h4（半数H4） |
|---|---:|---:|
| 状態 | 正常終了・Kaggle検査成功 | NaN後に外側時間切れ |
| 最後の保存重み | Learner-26 | Learner-30（途中、診断用） |
| 最後に記録された更新数 | 17,580 | 16,714 |
| 最後に記録された学習経過 | 10,890.9秒 | 10,235.5秒 |
| CSV集計試合数 | 110 | 132 |
| CSV相手内訳 | Initial 44、自己対戦66 | H4 66、Initial 24、自己対戦42 |
| 監査記録 | 110試合・68,076 step | 133試合・61,919 step |
| 保存lossの有限値サンプル | 156 | 180 |
| 最終保存重みのKaggle CPUロード | 成功 | 未実行 |

更新数・経過時間は最後にログへ反映された値。Bがその更新番号で故障したとは断定できない。
BはTrainerのスレッド停止後も試合生成がしばらく続き、epoch 30の表示で更新を待ち続けた。
Bの133件目の監査記録はLearner Blue対H4・382 stepで、CSVに未反映。
この1件を正常集計済み試合や学習済みデータとして水増ししない。

両陣営のCPU接続試験2戦は完走し、元H4との2,281行動が一致。
学習側の監査はA Blue55/Red55、B Blue67/Red66（BはCSV未反映1件を含む）。
各条件3プロセスのH4登録と、全監査記録でLearner以外のデータ除外を確認した。
共通番号110カードで配置・機体性能は一致。報酬・モデル等を含む両設定は、保存先/相手モード以外同じ。

## エラーと分かった範囲

Bの`training.log`に次の経路の例外がある。

`Trainer.run → train → compute_loss → get_action_dist → Categorical`

`ValueError: Expected parameter logits ...`、形状`(4, 64, 1, 9)`の正規化されたlogitsがNaNとなった。
これは評価試合0件の表示`evaluation stats = Nan (0)`とは別の、実際の数値異常である。
保存済みlossが有限でも、その後の未保存の更新や入力が正常だったことは保証しない。

配布Trainerは別スレッドで学習し、親側の`update_queue.get()`には例外通知も待ち時間制限もない。
学習時間の判定も更新受取後なので、スレッド停止時に3時間で正常終了できない構造になっている。
最終的にNotebook外側の3時間20分制限でプロセス群が停止し、summaryの理由は`時間制限: training.log`になった。
原本の`arms.B_h4.status=training`は異常時に更新されなかった値で、回収時点で学習中という意味ではない。
原本を変更せず、別のanalysisで失敗を記録した。

Bのactor詳細ログ`ray_logs/`と`checkpoint_check.json`は出力されていない。
外側停止ではlauncherの正常なfinallyによるログ保存に到達しない経路があるため、異常時にもログが残る設計が必要。

**NaNを最初に発生させた演算は未確定。** 失敗したbatch、直前の勾配、optimizer状態、
マスク適用前の方策出力が保存されておらず、観測/合法行動マスク/勾配/パラメータのどこが最初に壊れたか分離できない。
学習率や報酬を推測で変更したり、NaNを0へ置換して成功扱いにしたりしない。

## 保存と独立検査

実Notebook4セル・全63ソース・設定・配布wheelハッシュ・初期重み・TensorBoard・CSV・監査記録を照合。
環境はtorch2.7.0/Ray2.46.0、CUDA backward成功。全491原本（重み67を含む）にSHA台帳を作成した。
実torch/Ray/ASRC/TensorFlowはローカルで起動していない。署名URLの一覧キャッシュは/tmpのみ。

重み67件のうち63件が315テンソルを持つLearner重み、4件は非学習Policyの空state_dict。
限定したメタデータ読取りとNumPyによる格納値検査で、保存されたLearner重みはすべて有限だった。
検査器はNaNを注入したコピーの検出と、任意pickle globalの拒否を確認済み。
両条件の初期Learner-0は固定Learner-50と315格納ブロック一致し、最後の保存重みは273ブロックが更新されていた。
この検査は実torchロード/推論を代替しない。Bの最後の保存重みは故障前のスナップショットであり、学習完了を意味しない。

- [回収集計](recovered/gpu_h4_compare_20260928T115539Z_e085a7/analysis.json)
- [491原本のSHAと保存先](recovered/gpu_h4_compare_20260928T115539Z_e085a7/recovery.json)
- [重み格納値の検査](recovered/gpu_h4_compare_20260928T115539Z_e085a7/weight_storage_scan.json)

重みの保存先（Git対象外）:

- `checkpoints/2026-09-28_h4-gpu-comparison/gpu_h4_compare_20260928T115539Z_e085a7/A_control/training/20260928120313/policies/checkpoints/Learner-26.pth`
  SHA256: `e0218208c09383d53b2b5145a6df14faf7497f704915309b862a462f0d4ac0d8`
- `checkpoints/2026-09-28_h4-gpu-comparison/gpu_h4_compare_20260928T115539Z_e085a7/B_h4/training/20260928150800/policies/checkpoints/Learner-30.pth`
  SHA256: `3f204ad0030c5f0d17746923dce4e066d43d1e9bda932ee0c1dd43f22f1bbd75`

## 次の作業

1. batch入力/合法行動、マスク前後の方策出力、loss、勾配、更新前後パラメータを検査し、最初の異常位置・更新番号・再現用batchを保存する診断を追加する。
2. Trainerのスレッド例外を親へ伝え、待ち続けず停止する。強制停止時にもactorログを回収できるようにする。
3. 診断版の軽量試験とKaggle再現で原因を絞る。修正が学習条件を変える場合は両条件を揃え直す。Aの成功結果は再利用可否を判断できる状態で保存済み。

この時点では再実行Notebookは未作成、GPU再実行未開始。B途中重みをAと同時間学習済みとしてCPU比較へ流さない。
強さ・CPU3秒/7.5 GiB/オフライン・初回時間の安定性は未確認。固定Learner-50と提出ZIPは維持。
