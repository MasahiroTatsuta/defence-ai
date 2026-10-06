# 元hiddenの証拠診断と、同じCPUでの残り再推論

**2026-10-06完了**: 123 v1 complete、証拠診断8/8＋残り8/8成功、元の弾数検証12/12完了。全310原本の回収/独立再検算済み、実行中/待機0。以下は実行前に固定した仕様の記録。
[確定結果・検査証拠](../2026-10-06_ammo-hidden-recovery/result.md)。

変更前`a660d92`、診断仕様保存`bd00b84`。[前回回収の未解決事項](../2026-10-06_tf2f-ammo-recovery/next_steps.md)を切り分ける。Agent/固定L50/提出ZIP/元30 helper/旧image/CPU/offline/制限は保持し、新規対戦・学習・性能標本は追加しない。旧122のerror/failed/原本/lockは上書きせず保持する。

新規defence-ai123保存版1を1回だけ実行する。Inputは環境4 v2、重み11 v1、正常捕捉118/120/121各v1。保存済み全6状態のpickle/JSON/manifest/元policy/CPUをSHA照合し、原本をコピーする。errorの122 OutputはInputにしない。

成功したA300秒状態と、122で失敗したA243秒状態に対し、元入力・同入力反復・追加mask/hidden監視あり・監視あり反復を各1回、計8forward実行する。全回を別Python3.10 CPUプロセスにし、モデルをstrictロード後に元hidden/RNGを復元し、ウォームアップ推論を行わない。全回に共通の入力/出力の読取りを置き、捕捉時の追加mask/hidden検査の有無を比較する。対戦中の全側録を完全に外した試験ではない。

推論前の全観測/hidden/RNG/step引数/空間/モデル設定・CPU/vendor/capability/thread/重み/policy identity、実NNへのバッチ化済み引数、出力のaction/logits/hidden/RNG advanceを保存する。出力記録を元hidden等のassertより前へ移したので、再現不一致でも完全な側録が残る。非有限なlogits/hiddenはlossless bytesで保持し、合法値は有限、禁止maskの正常な−infのみ許可する。

診断で元の行動・hidden・RNG・logits・実モデル入力がすべて完全一致し、同入力反復と追加監視の有無でも全bytesが一致した場合だけ、別stdlib検査helperが残り2条件/8再推論を許可する。介入陽性は進行条件にしない。元再現不一致は「診断として記録できた」と「再開条件合格」を区別し、健全な不一致ならNotebookは診断完了・再開停止として保存する。非有限値・壊れた入力・制限超過等はエラーで停止する。許容誤差は追加しない。

再開時も同じNotebook内で処理し、CPU/vendor/model/flags/torch config/affinity/hostnameとNotebook親PIDが変わっていないことを各回に検査する。別Notebookへの移行でCPUが変わるのを避けるための構成変更で、診断側録→独立helperの全原票検査→完全一致時のみ再開、最後にMac側でも全原票を独立再検査する。8再推論の途中で元再現等が失敗すればその出力も保存し、後続を開始しない。同じslugへの再送や、通るCPUを得るまでの自動再試行は行わない。

残りの各条件はA元入力・TF2F元入力・TF2F同入力反復・TF2F残弾parent[0,17]だけ同時刻A値へ戻す入力。各回のhidden/RNGは別コピーで元状態から開始する。519秒の5→5対照は全入力/行動/hidden/RNG/logitsが一致する必要がある。追加実行は最大16forward（証拠診断8＋条件付き再開8）。前回成功4推論と今回の残り8だけで元の12推論を数え、証拠診断8を性能や元の12へ加算しない。

軽量・実原票fixture10群合格。4つの実保存出力による全bytes検査、1値だけの変更/hidden・mask・偽成功の拒否、健全な不一致は側録として保持して再開ゲートは拒否、反復/監視/乱数差による停止、assert前の側録保存、1forward/無ウォームアップ、同Notebook段階ゲート、未完了/完了件数・採用なしを確認。Macでtorch/Ray/ASRCAISim1/pickleを起動・ロードしていない。実NNはKaggle検証待ち。

開始は保存済みコードの`start_watcher.py --launch`。監視器は保存実版/4セル/実旧image/CPU/Private/offline/Input実版をGET照合しPOST一度、完了後にfetch_kernel.pyで自動回収・原票再検査する。進行は`controller_state.json`、検査は`job01/recovery_report.json`、結果は`aggregate.json`。Macの電源・通信・蓋を開けた状態を維持する。現行Agent/L50/ZIP・正式no_candidate_selected/TF2F不採用は維持する。
