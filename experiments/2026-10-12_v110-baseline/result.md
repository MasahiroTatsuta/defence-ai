# 配布版1.1.0の基準評価300戦（2026-10-12）

**停止・回収完了（2026-10-12 16:36 JST再確認）**: job01〜06の180戦は全原票検査合格。job07/233の15完走は診断のみ、16戦目L50/BM Blue初回3.000461秒のタイムアウトから代替ランダム行動/無効targetで終了コード1。計196開始/195完走/1失敗/104未開始、300戦未完了でfailed_not_evaluable/no_candidate_selected。job08〜10新規開始停止、並行job06も回収済み、実行中/回収待ち0・監視/caffeinate終了・Mac常時稼働不要。自動error数0は原票未生成の失敗を数えておらず、独立検査で失敗1件を確認した。全1,557原本のSHAと195完走を再検査。次は初回行動の内訳計測・短縮、同版をそのまま再送しない。
[停止原因・確定件数・次の作業](../2026-10-12_v110-baseline-failure/result.md)。以下は開始時の履歴・事前計画。

**開始済み（2026-10-12 11:37 JST）**: 実装8a280fcを保存後、[defence-ai227](https://www.kaggle.com/code/masahirotatsuta/defence-ai227)保存版1/kernel138253921へPOST一度。認証GETで実保存4セル/固定image/CPU/GPU・TPU Off/Internet Off/Private/Input226 v1＋新版Dataset v1を照合し、現在running。検証済み0/300、最初30戦の実行中。nativeロード・Inputマウント・torch seed固定後の実完走は回収前のため未確認。job02〜10は未開始。最初30戦の全原票合格後だけ残270戦を最大2並列で自動開始・回収・独立検査。監視59481/caffeinate59482生存、追加Save/再POST不要。監視終了までMacの電源/通信を保ち、蓋を開けた状態を維持する。半日程度を見込み、監視上限24時間。今回の新Dataset/学習/Agent・重み・ZIP変更は0、自動採用なし。
[開始受理](job01/launch/accepted.json) / [実保存設定](job01/launch/latest-metadata.json) / [監視記録](monitor-start.json)。

以下は計画・検査と運用手順。

新版CPU疎通7/7合格を受け、[事前計画](plan.md)をa258239へ固定した。
H4対BenchMark、固定Learner-50対BenchMark、Learner-50対H4を各100戦、計300戦。
各条件は同じ50 seed（26101210〜59）を赤青両方で使い、6戦を同じNotebookへ置く。
10 Notebook×5 seed×6戦。Notebookごとの上限4時間、最初30戦合格後に最大2並列。
実行/検証数は[controller_state.json](controller_state.json)、集計は[aggregate.json](aggregate.json)で確認する。
これらは開始後に生成される。原票が全300戦揃うまではnot_evaluable。

主評価はL50対H4の赤青平均スコアの0.5との差、副評価は共通BenchMarkへのL50−H4の対応差。
平均・SEは独立50 seedの赤青平均を単位に計算する。陣営差・勝敗・全エラー数・時間/RSSも確認する。
主評価が正2SE以上、副評価に負2SEの悪化がなければ独立追試候補まで。自動採用はしない。
旧版の成績・診断7戦は加算せず、現行Agent/重み/ZIP/no_candidate_selectedを保持する。

Private Inputはdefence-ai226保存版1の新版runtime/固定ZIPと、asrc-simulator-v110-20261012保存版1。
固定image/Python3.10/CPU4/GPU・TPUなし/Internet Off、初回モデルロードを含む3秒/7.5GiB。
新9wheelのinstalled bytesと全環境・固定Agent/ZIP・評価コードSHAを毎Notebook検査する。
random/numpy/torch/シミュレータのseedを固定し、行動の確率選択は変更せず、warmupなし。
各試合は別process。Kaggle内の原票検査も対戦と同じPython3.10 executableで実行する。

軽量8群：300カード/10 Notebook AST・SHA、全乱数seed/warmupなし、最初30戦/並列/停止ゲート、
seed単位SE/全件完了時だけの判断、不正な保存設定の拒否、POST応答消失/空error原本の不変回収、
実旧原票をコピーした30戦fixture/異常8件、失敗時の他系統回収。
ローカルのnative/torch/Ray import・実対戦・外部通信0。実マウント・seed固定後の実完走は別途必要。
[軽量検査記録](verification.json)と[固定全カード](campaign.json)を参照。

開始前に自己所有一覧で新slug不存在、Input226版1 complete/固定image、Private Dataset版1 readyを認証GET確認する。
開始POSTは各Notebook一度だけ、応答不明時はlockを保持してGET確認。追加Save/再送は行わない。
監視が成功/失敗とも原本・実保存版・一覧/コード/ログ/SHAを回収し、30原票と初期条件の一致を独立検査する。
欠損・エラー・NaNは成功へ加算しない。一方に異常が出たら新規開始を止め、他方を回収して終了する。
TFの既知metadata競合2件は旧環境から継承した記録を残す。今回を最終投稿環境の全確認とは扱わない。

```bash
.venv/bin/python experiments/2026-10-12_v110-baseline/controller.py --watch
# 実行中に後続の新規開始だけ止める場合
.venv/bin/python experiments/2026-10-12_v110-baseline/controller.py --stop-new
# 追加開始をせず保存版を回収する場合
.venv/bin/python experiments/2026-10-12_v110-baseline/controller.py --recover-only
```
