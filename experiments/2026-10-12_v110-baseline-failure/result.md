# 新版基準評価の停止原因と回収結果（2026-10-12）

defence-ai233保存版1の16戦目で、Learner-50の**初回行動が3秒制限を超過**した。
対象はseed26101242、Learner-50対BenchMark、Learner-50がBlue。
計測は3.000461049秒で、両陣営の計測配列は各1要素。初回の行動は返却できていない。
重み読込みを含む最初のチーム行動全体の計測であり、モデル構築・読込み・推論の内訳は未計測。

公式fight.pyのstep_fowardはTimeoutErrorを受けると`TimeOut`を出力し、
`action_space.sample()`のランダム行動へ切り替える。この代替行動がBlueF4の無効な
target=4を含み、Agentのdeploy検査で例外、GymManager.stepで`RuntimeError: std::exception`、
対戦プロセスが終了コード1となった。標的maskの例外はこのタイムアウト後の経路で発生しており、
今回のログからNNの通常の標的選択に不具合があるとは判断しない。
冒頭のfrozen modules/Debugger警告は停止原因を示していない。
ログのstdout/stderrは混在しているため、表示順だけで因果順を逆転しない。

失敗時RSSは950,054,912 bytes（約0.885 GiB）で、7.5 GiB制限未満。
Python3.10.12・CPU affinity4・GPU/TPU Off・Internet Off・Private・固定image/Input版を再確認した。
事前warmupはなく、評価コードの3秒制限とAgent/重み/ZIPは変更していない。

## 回収・検査

| 項目 | 確認結果 |
|---|---:|
| defence-ai227〜232、保存版1 | complete、6 Notebook×30戦＝180戦を正式原票再検査 |
| defence-ai233、保存版1 | error、完走15戦を診断として原票再検査、16戦目で1件失敗 |
| 対戦開始数 | 196戦（完走195、失敗1） |
| 未開始 | job07内14戦＋job08〜10の90戦＝104戦 |
| 全回収原本 | 1,557ファイル、47,118,576 bytes、inventory全SHA照合 |
| 完走195戦の行動最大 | 2.843826888秒（初回行動） |
| 完走195戦のRSS最大 | 1,029,722,112 bytes（約0.959 GiB） |
| 現在実行中・回収待ち | 0 |

195完走すべて公式得点再計算、有限値、両陣営3秒未満/RSS7.5 GiB未満、seed、
Python/executable、warmupなしを照合した。6完了jobは既存の全原票検査結果とも完全一致。
job07の15完走も同じ検査器で成功し、未生成の16戦目原票は成功として扱えないことを確認。
全7 jobのpayload/helper/環境/配布manifest・固定Agent12ファイル・モデルSHAを照合した。
最新の認証GET（2026-10-12 16:36:12 JST）でも各版1・保存4セルSHA・実image・Private/CPU/offline・
Input226版1＋新版Dataset版1が固定計画と一致した。

自動監視はjob07の失敗を検出してjob08〜10の新規開始を停止し、並行実行中のjob06も
全30原票の回収・検査まで終え、16:20:49 JSTに`failed_stopped_new_starts`で正常終了。
監視59481/caffeinate59482の終了も確認した。Macを常時稼働させる必要はない。
今回の再確認はGETとローカルstdlib検査だけ。POST/新規対戦/学習/ローカルnative実行は0。

## エラー数と採否

元のcontroller_state/aggregate/failure_reportの`confirmed_match_errors=0`は、
`all_match_errors_known=false`と一緒に読む必要がある。自動分類は生成済み原票のerrorだけを数える。
今回の失敗は原票生成前で、match.log/metrics/summaryから別途**対戦失敗1件**を確認した。
summaryにも`failed_matches=1`がある。`error_matches=0`をエラーなしの根拠にしない。
自動記録を後から書き換えず、この[独立検査結果](verification.json)へ確定数を保存した。

正式集計は180/300戦の`failed_not_evaluable`。
失敗jobの15完走は保存・検査したが、性能集計への追加は0。
全300原票合格の事前条件を満たさないので、途中成績の2 SEを採用根拠にしない。
no_candidate_selectedを保持し、旧版成績・疎通7戦も加算しない。

## 次の作業

まず実験専用に、初回行動のモデル構築・torch.load/load_state_dict・初回推論・
分布生成/行動選択の内訳を記録する。実際のCPU評価環境で測り、測定の追加負担も確認する。
3秒の外へwarmupを移して合格させたり、時間制限を緩めたりしない。
遅い箇所を特定した後、重み・通常の行動・hidden・乱数消費を保つ短縮案を検証する。
モデル構築の乱数消費が変わる場合は固定seedの確率的行動にも影響するため、互換性を独立確認する。

短縮版は別実行版として固定し、失敗条件を含む両陣営の冷状態CPU診断から始める。
単なる同条件の再試行成功だけで今回の失敗を解消したとは扱わない。
旧失敗の原本/版/POST lockを保持し、300戦の継承・再測定範囲は互換性確認後に事前固定する。
内訳計測・短縮・新規対戦再開は今回未実施。

[独立再検査コード](audit.py) / [最新API照合](current-api/verification.json) /
[元の300戦計画・集計](../2026-10-12_v110-baseline/result.md) /
[失敗match.log](../2026-10-12_v110-baseline/job07/recovered/files/v110_baseline_j07_20261012T061346Z_065f5a/matches/15_26101242_L50_BenchMark_Blue/match.log) /
[失敗metrics](../2026-10-12_v110-baseline/job07/recovered/files/v110_baseline_j07_20261012T061346Z_065f5a/matches/15_26101242_L50_BenchMark_Blue/metrics.json)。
