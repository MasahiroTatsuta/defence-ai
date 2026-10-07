# EP2検査器の版違いを修正して段階再開

2026-10-07、変更前3b654af。前回195の停止原因はNotebookホスト3.12と対戦3.10のsum算術差。旧193/194/195のコード・失敗・原本・受入数・POST lockを保存したまま別実験に修正を実装した。

## 修正

run_batch.pyはep2_verifyをホストへimportせず、check_host.pyから固定/tmp/defence_submission_venv310/bin/pythonでcheck_worker.pyを起動する。check_match・diagnostic_pair・performance_pairすべてをそのプロセスで実行する。workerとep2_verifyの入口で3.10以外を拒否する。ホストは有限JSON、Python版/実行ファイル、要求と応答/ログ/helperのSHA、時間/メモリ/CPU affinityを照合する。回収器は各応答を原票から独立再計算し、カード順/対/固定アンカーに結び付ける。

検査1回600秒、ピークRSS7.5 GiB未満、Kaggle affinity[0,1,2,3]、全体21600秒を維持。検査の時間/RSS/要求/応答/ログはchecks/に保存し、対戦行動計測とは別に記録する。対戦1800秒、行動3秒、実行メモリ7.5 GiBも変更しない。

selection_probe.pyはb52aceac93ce68b08bbebea3feff242d96d07428842dfd8988ee012fdc798803のまま。NN4ヘルパーとcheck_nnのAST、元30ヘルパー、Agent/L50/ZIPは不変。sumをfsumへ替えず、NN/geometryに許容差を加えない。新しい学習・追加forward・入力/弾数/履歴/RNGの操作はない。

## 検証

193/194の合格済み4診断を別Python3.10プロセスで全原票/NN/同CPU対から再検査し、元報告と一致。継承manifestには旧ソース/Notebook/成功報告/原本と、195 error/原票/失敗/lock/前回回収証拠をSHA/サイズで固定した。195の2戦を正式診断や性能へ加えない。

軽量・保存値検査10群: 全30 Notebookの4セル/埋込みヘルパー/計画、101標的変更判断と匿名ID/入力不変、32実adapter fixture・24死亡/非接近/同順位guard・境界10/異常9、6保存Aの全4,789 NNと固定8分類、Input欠損/改ざん/重複拒否、NN capture・mask/hidden/RNG/bytes、転送中断/空出力/他系統回収/開始ゲート、全180新カードと継承4/段階最初単独/最大2/対応20seed SEを検査する。

さらに保存193〜195の6戦・4,922 NNと3対を実workerのPython3.10 subprocessで検査する。前回全2,461判断/630秒1bit差の資料を固定し、3.12ホストから実wrapper経由の試合/対検査で3.10結果との完全一致を確認する。3.12直接import拒否、応答改ざん63ケース、異常JSON/検査失敗保存、回収器へのカード順と対の拘束も確認する。MacのCPU/executableだけを置換する明記済みfixtureは実Kaggle証拠に使わない。ローカルの実ASRC/Ray/torch/pickle実行はない。

最終合否と実装SHAはverification.json、全保存worker回帰はchecker_regression.json、継承の固定SHAはinheritance.json。これらは提出互換性や実Kaggleでの修正成功を保証するものではなく、最初196の実原票で確認する。

## 固定計画

| 段階 | 旧正式継承 | 新規 | Notebook |
|---|---:|---:|---|
| 読取り同CPU A_reference→EP2_readonly | 4 | 8 | 196〜199 |
| 動作同CPU A→EP2 | 0 | 12 | 200〜205 |
| 性能比較 | 0 | 160 | 206〜225 |

196は195と同じseed26100611・Blue・BenchMark・通常A_reference→EP2_readonly。元正常Input174 v1と411秒BlueF1入力SHAを使う。Input195/102は追加しない。この再実行は原因判明後の検査器修正を試すもの。CPU変更を狙う再送は行わない。

正式24診断・8観測分類・死亡fixture/runtime guardが全て通過してから元seed26100710〜29/陣営/相手/順序の160性能比較。対H4の20seed赤青平均対応差とSE、正2SE/SE>0、相手/陣営悪化フラグなしでも独立追試候補にとどめる。追試26100730〜49は未開始。no_candidate_selected・自動採用なしを維持する。最終225は全段階合格時の予定である。
