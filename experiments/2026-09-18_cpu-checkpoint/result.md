# CPU評価用Notebookの準備記録（2026-09-18）

## 2026-09-21: defence-ai2 保存版2を回収、CPU8戦完走

`cpu_checkpoint_20260921T131100Z_b9ec01` は1,449.72秒（24分10秒）で正常終了。
BenchMark/H4 × Red/Blue × 2の全8戦でエラー0。torch2.7.0+cpu、GPUなし、CPU割当4以内。
保存版30 Learner-2のSHA256、同梱34ファイル、ソースツリー、wheel一覧、Notebook ASTを照合した。
各対戦の結果・時間・RSSを原本から再検査。原本67ファイル＋Notebook/metadata/logは
`recovered/cpu_checkpoint_20260921T131100Z_b9ec01/` に保存。重みはGit対象外。
今回の取得先は `masahirotatsuta/defence-ai2`。元の `defence-ai` はGPU保存版30のまま。

| 相手 | 試合数 | 学習モデルの勝敗 | 平均スコア | 標本SE |
|---|---:|---|---:|---:|
| BenchMark | 4 | 0勝4敗0分 | 0.269803 | 0.007227 |
| H4 | 4 | 0勝3敗1分 | 0.350115 | 0.050316 |

チーム全機の行動最大2.428835秒（初回モデル生成・重みロード含む）、初回を除く最大0.603067秒。
上限3秒に対し初回の余裕は約0.57秒。今回の全8戦は通過したが、今後のモデル変更時にも再確認する。
評価プロセス全体の最大RSSは708,386,816 bytes（約0.660 GiB）で7.5 GiB未満。
2 epochだけの重みは計0勝7敗1分。CPU実行経路の疎通成功であり、H4を置換する根拠にはしない。
次はGPU学習を延ばして重みを再評価する段階。オフライン・最終ZIP検査と性能比較は残る。

以下は準備・修正時の履歴。

実CPUシミュレーションは未実行。変更前を `791c913` に保存した。
保存版30の回収Notebookに同梱された学習ソースを展開し、全46ソースhashを照合して利用。
Agent設定は当該FactoryのMyAgentSample01S、モデル設定は実行済みsmoke_config.yamlから抽出。
重みは同じ実行のLearner-2.pthで、SHA256末尾は `283fd62e4`。

初版Notebookは評価コードと重みを同梱して約5.2 MiBとなり、Kaggleのkernel source 1MB上限で
Save Versionに失敗した。Notebook版も貼付版と同じ外部参照方式へ変更した。
生成物はGit対象外のcheckpoints配下。push・Secret・重みのDataset化は不要。
保存版30のNotebook Outputと既存simulator DatasetをInputに追加して実行する。

貼付セルの5.2 MiBの大半が4.36 MiBの重みを表すBase64で、ハッシュ一覧ではなかった。
貼付版は保存版30のNotebook Outputからソースと重みを読む方式に変更した。
個別ファイルのハッシュ一覧もセル外へ移し、セルに残るSHA256はソースツリーと重みの2個だけ。
重み込みの旧Notebookは廃止し、同じファイル名を1MB未満の薄いNotebookで置き換えた。

2026-09-19初回Kaggle実行はセル1で停止。保存版30 Outputのgit cloneには、GitHubへ含めていない
回収済みH4ディレクトリが存在しなかった。学習・対戦・環境構築の開始前で、結果は未生成。
H4の5ファイル（計42,845 bytes）を薄いNotebook側へ同梱し、保存版30に存在するものだけを参照するよう修正。
実際と同じくInput側にH4がないfixtureで、H4復元・全ソースツリーhash一致と後続4セルを再検証した。
修正後Notebookは66,276 bytes（約67KB）で、Kaggleの1MB上限を十分下回る。

計8戦（BenchMark/H4×赤青×2）。1戦10分、環境構築45分＋CPU torch10分、全体3時間で子孫プロセスも監視する。
元の評価器の行動3秒・メモリ7.5 GiBは変更しない。元評価器のtracemallocに加え、
チーム行動時間とプロセス最大RSSを記録する。初回のモデル生成・strictロードも時間に含める。
方策は配布StandaloneHandyRLPolicyの機体別LSTM状態を保持し、no_grad・evalでCPU推論。
NumPy整数をPython整数に変換し、行動空間とJSON化を検査する。欠損/不一致重みは失敗とする。

ローカル検証済み：同梱34ファイルのハッシュ/構文、学習モデル設定一致、4セル連結のfixture、
8戦の割当、途中失敗時の保存、タイムアウト/陣営例外/NaN/遅延/RSS超過/結果欠落の拒否、
Gymと同じcontains契約の空間による行動型検査、スタブ方策の欠損/不一致重み拒否、計測ラッパーの例外時保存。
本物のtorchモデル構築とシミュレータ上の推論はKaggleで確認する。
成功後にGPU学習時間を延ばす。8戦のスコアだけで性能の採用判断はしない。
