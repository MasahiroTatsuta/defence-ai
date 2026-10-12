# 新版の初回行動内訳診断（2026-10-12）

**初回8診断を全回収・独立再検査（2026-10-12）**: defence-ai237 v1/kernel138290974 complete、90原本/5,562,899 bytesの全SHA・実4セル/image/CPU/Private/offline/Input226 v1＋新版Dataset v1・環境/Agent/固定重みを照合。初回8/8成功・失敗0、2.188604〜2.346054秒、最大RSS0.900375 GiB。4同CPU対の観測/NN/hidden/315state/行動/乱数前後SHAが完全一致し、今回の計測中立性を確認。root forwardの4回合計は1.925311〜2.068784秒（全体87.97〜88.24%）、重み読込み0.109428〜0.116346秒。短縮対象は初回推論内部へ絞るが、内部原因・短縮効果は未確認。phase 1計測完了、次はphase 2の内部切分けと短縮案実装。対戦完走/性能追加0、旧233失敗1件・旧300戦failed_not_evaluable/no_candidate_selectedとAgent/L50/ZIPを保持。監視は18:31:18 JST回収完了、両PID終了・実行中/回収待ち0、追加Save/再POST・Mac常時稼働不要。今回新規対戦/推論/学習/POST/ローカルnative0。以下は以前の履歴。
[独立再検査・初回内訳](../2026-10-12_v110-cold-action-recovery/result.md)。以下は開始時の固定条件と実行記録。

**開始済み（2026-10-12 16:56:47 JST）**: 実装1f0c025保存後、defence-ai237版1/kernel138290974へPOST一度。実保存4セルSHA/image/CPU/Private/offline/Input226 v1＋新Dataset v1をGET照合してrunning。初回8診断/性能0戦、内訳と中立性は未回収。監視65961/caffeinate65962がGETだけで全原本回収・独立検査まで継続。追加Save/再POST不要。監視終了までMac電源/通信・蓋を開いた状態を維持。短縮案の実装/採用・300戦再開はまだ行わない。
[受理](job01/launch/accepted.json) / [現在の状態](controller_state.json)。以下は固定条件。

変更前7d786f3、事前計画36db20e。失敗seed26101242のL50対BenchMark/対H4を赤青で、
capture_onlyとphase_timingの同CPU対として固定。8診断は各冷状態の別processで、
最初のL50チーム行動を測った時点で終了する。対戦完走・性能標本は0。
Input226 v1＋新版Dataset v1、固定image/CPU4/Python3.10/offline、3秒/7.5 GiB、
warmupなし、Agent/L50/ZIP/旧失敗原本/no_candidate_selectedを保持する。

モデル構築（形状確認のdummy forwardを含む）、torch.load、load_state_dict、root forward、
分布生成、sampleの内訳を観察する。spanはメモリ内だけに保持し、SHA・保存は測定後。
capture_onlyも同じ入出力観察経路を使い、componentの時計読取りだけを無効にする。
両版の観測/NN入出力/hidden/315モデルstate/行動/Python・numpy・torch RNG前後SHAを照合する。
初回タイムアウトは途中span・例外を保存し、全対成功・中立性確認とは扱わない。
診断は最初のチーム行動で終了するため、タイムアウト後のランダム代替/native stepへは進まない。

stdlib/スタブ8群と既存RuleBased軽量テストは合格。実CPU計測・中立性・短縮案は未確認。
新Private CPU Notebook237保存版1を一度だけ開始し、GET監視で全原本回収・独立検査まで継続する。
実際の受理・実行数はlaunch/controller記録で確認する。Kaggle実行の事前承認は元の継続指示に含まれる。
今回の診断の結果を見てから、別実行版の短縮案と検証範囲を固定する。

[事前計画](plan.md) / [軽量検査](verification.json) /
[4セルNotebook](../../kaggle_nb/notebooks/v110_cold_action.ipynb)。
