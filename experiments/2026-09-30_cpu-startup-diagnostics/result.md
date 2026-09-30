# 保存版2の回収と初回行動診断の準備（2026-09-30）

**追記**: defence-ai10保存版1の初回行動診断は回収完了。[診断結果](diagnostic_result.md)を参照。以下は診断実行前の記録。

## 回収結果

`masahirotatsuta/defence-ai9` 保存版2、実行ID `cpu_weights_resume_20260929T124741Z_beb663`。
fetch_kernel.pyのAPI/取得関数で全1,333出力（207,937,892 bytes）と実Notebook/metadata/logを回収。
[目録](recovery_inventory.json)にサイズ・SHA・保管先、[検査結果](recovery_report.json)に照合内容を記録。
実Notebookはrevision 3と一致。変更前状態の保存コミットは `bff2a30`。

- 検査済み **81/132戦**（旧33＋新48、疎通12＋本評価69）。27組の初期条件一致、各試合の結果・行動・発射記録・重みを再検査。
- 過去の準備Input誤選択は解消。正しいdefence-ai4のruntimeを使用。
- 過去の発射記録失敗カードは750フレームの全行動/機体状態/判断/勝敗が一致し、破壊済みミサイル1発の記録追加を確認。
  この同条件カードにおける修正確認であり、全カードでの再現性を保証するものではない。
- 原本は **failed**、比較は **not_evaluable**。残り51戦。実行時間はsummaryで約3時間30分。

82戦目 `evaluation_BenchMark_26092915_Blue_L50` は最初の自軍行動で実際のTimeoutError。
行動wall 3.113291秒、CPU 3.017604秒、RSS 976,556,032 bytes（約0.91 GiB）。環境step 0、初期フレームのみ。
3秒制限違反の無効試合を1件として保持し、敗北や完走へ変換しない。
完走81戦の最大自軍行動は2.825295秒、最大RSS 1,012,809,728 bytes（約0.94 GiB）。

スタックは初回forwardのMultiheadAttention→`torch._check_with`→
`torch.fx.experimental.symbolic_shapes`→SymPyの初回import中に停止。
同じ計測内のモデル生成・重みロード・それ以前の推論時間は分離されていないため、3秒全部がSymPyとは断定しない。
冒頭のfrozen modules警告はこのTimeoutErrorの原因を示すものではない。

## 次の診断

[手順](plan.md) / [Notebook](../../kaggle_nb/notebooks/cpu_startup_diagnostics.ipynb) / [貼付4セル](../../kaggle_nb/notebooks/cpu_startup_diagnostics_cells.md)。
新規defence-ai10推奨、CPU/Internet Off、defence-ai4保存版2とdefence-ai9保存版2のOutputだけをInputへ追加。
28回の新規プロセスで元コードとimport位置変更候補の初回4機行動を比較する。モデルは毎回未ロードのまま3秒計測へ入る。
候補は一時Agentコピーに依存importを一行加えるだけ。元の固定ZIP・重み・戦術・モデル構造は変更しない。

評価器のAgent importは元から行動計測前。候補はその初期化段階へ依存importを移し、初期化時間も別記する。
推論の事前実行、モデルの事前ロード、3秒/7.5 GiBの緩和はしない。CPUは最大4コア、tracemallocを維持。
各方式14回、同じカード2反復、順番を交互にする。OSのファイルキャッシュは残るので完全なマシン再起動比較ではない。
初期状態/設定/乱数SHA、過去の初回行動および方式間・反復間の初回行動一致を検査する。
既存失敗カードには成功した初回行動参照がないため、初期条件照合と方式間・反復間の比較だけになる。

これは初回行動だけの診断で、対戦成績ではない。元コードや候補の初回タイムアウトは記録して次へ進めるが、
不明な例外・行動不一致・SHA不一致・予算超過は全体停止する。タイムアウト0でも提出適合や性能改善とは認定しない。
残り51戦の再開は診断回収後。候補コードを変えた評価を既存81戦に無条件合算しない。

## ローカル検証と未確認事項

`.venv/bin/python experiments/2026-09-30_cpu-startup-diagnostics/verify_local.py` 成功。
実main制御経路の代用環境、3秒/未ロード条件、タイムアウト保持、実Output2点の配置から重み準備、4セル28試行の流れを確認。
行動/RNG/helper改変、事前モデルロード、予算不足、不明な例外の拒否、候補がタイムアウトした場合も失敗として残ることを確認。
候補と元コードのAST差分がimport一行だけであることと、生成Notebook/貼付セルの一致を検査。
実torch/Ray/ASRC/TensorFlowはローカル未起動。Kaggleの実初回速度・候補の行動一致・両陣営完走は未確認。
固定提出ZIPのSHAは `a9044de9fb2d1d6feaaf4e656c9b4ace20089927f4f219def75d1ad0014f8d54` を維持する。
