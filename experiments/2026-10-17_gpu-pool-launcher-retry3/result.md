# v1.1.0 GPU学習ランチャーと実GPU疎通

変更前コミット3b11b62。事前計画 `2026-10-16_pool-and-training-plan` は変更しない。
元提出L50のNN/13ファイル・学習batch4/replay64/20000・報酬R0を固定し、
A=旧Initial/自己コピー、B=固定H4/L50の相手生成だけを切り替える。
CPU actor2本・GPU learner1本、両群は同じT4 UUIDでfresh processを順次起動する。

今回の範囲はA4戦+B4戦・各32更新以上の疎通。本学習各3時間・性能比較・提出は開始しない。
中央の生成indexでseed/赤青/固定周期を決め、実初期位置と速度も対応照合する。
固定/Initial/過去コピー側のobs/action/hiddenがreplayへ入らないことを圧縮実データで検査する。
初期全315テンソル/worker/latest-selfの一致、optimizer/replay fresh、CPU actorのCUDA無効と1thread、
数値故障注入10ケース、合法maskの-inf、実GPU更新、原子的重み保存、strict CPUロードまで確認する。

実装は `build_notebooks.py` → `verify_local.py` → ソースコミット →
`launch.py preflight` → executionコミット → `launch.py push` → `watch.py`。
pushは排他的POST lockで一度だけ。監視は30秒GET、終了後全出力/実4セル/版/環境/Input/SHAを回収検査する。
エラー時は原本とlockを保持し、別実装版へ修正して同条件を再実行する。

旧GPUイメージはlive GETでT4/保存版2の一致を確認。2026-10-17の起動前GPU quotaは30h、予約0h。
fresh Linux Python3.10環境へv1.1.0の9wheelを再インストールし、全installed bytes/ヘッダを検査する。
TensorFlow2.13が宣言するNumPy/typing制約の既知不一致のみ保存し、他のpip check不一致は拒否する。
ローカル検査はstdlib/stub/ASTのみで、ASRC/torch/Ray/NumPy/重みロードはしない。

実行状況は `watch_state.json`、版固定は `job01/execution.json`、
回収合格は `job01/recovery_report.json` を正本とする。未作成の記録は未実行。
本学習CLIは疎通の全API回収合格ゲートを要求する。本学習Notebookと3時間の実測は別工程。

## 起動記録

実装192ec6f/起動固定ffb1278後、defence-ai266 v1へPOST一度。
APIでrunning・kernel identity・実4セル/カーネル・Private/GPU/T4/Internet On/固定イメージ・Input264/265各v1＋新版Dataset v1を照合。
監視37240/caffeinate37241、同セッションで継続。疎通検証0/8、本学習/性能/投稿0。

266はRay actor内のAgent登録漏れで、dummy環境reset時にPoolFrozenL50Agent未登録として停止。
環境/新版wheel全bytes/CUDA backward/10数値故障注入と有効行動境界は合格、試合/更新0。
全API・全原本・実4セル/画像/環境/Inputと各SHAを照合。失敗原本とPOST lockを保持する。
追加初期化関数をcontextへ渡すだけでは当該GymManagerで実行されなかった。
別retry1でLearnerとWorkerのコンストラクタから明示実行し、同条件で再実行する。

## retry1

266の失敗全148原本/5,773,765 bytesを5c99605へ保存後、別dirへ修正。
追加initializerをcontextへ渡すだけではなく、Learner/Workerの実コンストラクタで環境構築前に登録する。
両コンストラクタをstub環境で実行して登録順を要求する回帰検査を加え、軽量9群合格。
提出18ファイル/重み/報酬R0/学習数値/8カード・seed/限界を保持し、新版で同条件を再実行する。

修正57e5c84/起動固定972ae2b後、defence-ai267 v1へPOST一度。
実4セル/Private/GPU/T4/Internet/固定image/Input照合、monitor38683/caffeinate38684。
GPU残量29.87848h、検証0/8、本学習/性能/投稿0。同セッションで監視を継続。

267はAgent登録/全315tensorの初期一致/CPU actorのCUDA無効・1thread/GPU learner準備を通過。
最初のresetで元Environment.overriderがnljson seedへ整数を加えTypeError。試合/更新0、全原本を保持。
別retry2で所有コピーのoverrider入口をPython dictへ変換し、worker offsetを事前補正して中央seed一致を維持する。

## retry2

267の全173原本/14,533,075 bytesを保存。準備までは実GPU/CPU actorとも合格、episode resetで停止。
所有コピーのEnvironment.overrider入口でnljsonをPython辞書へ変換する。
元のworker/vector offsetを事前に差し引き、実seedの中央指定値との厳密一致を維持する。
実set_matchと実overriderをnljson stub/worker2種・dummy2種で連結実行し、4ケースすべて中央seed一致。
軽量9群合格。元18提出ファイル/NN/報酬/学習数値/8カードと時間上限を維持。

修正実装と実行記録をコミット後、defence-ai268 v1へPOST一度。
実4セル/Private/GPU/T4/Internet/固定image/Input照合、monitor39774/caffeinate39775。
GPU残量29.75214h。検証0/8、本学習/性能/投稿0。同セッションで監視を継続。

268はnljson型変換を通過したが中央seed不一致で検査停止。
配布C++はworker indexをEntityManagerのstatic変数へ保持し、_policySetupのdummy環境(-1)構築で上書きされる。
Python側のworker属性による差引きでは一致しないため、retry3では中央seedを明示キーへ保存し、
元overriderのworker加算後へ依存せず、中央seedを直接選ぶ。検査を緩めず原本を保持。

## retry3

元overriderへ中央seedの優先分岐を追加し、通常の非pool環境には従来のoffset分岐を残す。
Managerのseedそのものも中央値で要求し、C++ reconfigureのsetSeedと最終configを同値にする。
実set_match/overriderの12組（Python workerとnative worker不一致を含む）で指定seed一致。
実seed/期待値/両worker/vector番号も各初期化へ保存する。軽量9群合格、比較条件/報酬/重み不変。

起動前レビューでnative worker/vectorがmethodではなくread-only propertyと確認し、
未POSTのpreflightをaborted_preflight_before_postへ保存して修正/再検査。POST重複なし。
修正保存・実行固定後defence-ai269 v1へPOST一度、実4セル/環境/Input照合。
monitor40949/caffeinate40950、GPU残り29.62915h。検証0/8、本学習/性能/投稿0、同セッションで継続監視。

## 全回収・独立検査完了

269の8戦・64更新、全472原本/51,663,489 bytesを検査合格。
Notebook27分9秒、疎通12分36秒。両群NN有限/変更/strict CPUロード、初期物理4対一致、固定側replay0。
監視/旧全PID終了・実行中/回収待ち0。全結果と後続release版の範囲は
[全回収結果](../2026-10-17_gpu-pool-recovery/result.md)を参照。
