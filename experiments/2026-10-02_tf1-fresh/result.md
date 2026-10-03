# TF1と通常Aの未使用20 seed/160試合比較（2026-10-02）

**2026-10-04全160件回収・原票検査完了**: 旧12完走を一度だけ取り込み、残り148件を2系統/19回で完走、全160試合/80対・対戦エラー0。主H4のTF1−Aは＋0.056761/SE0.048223（1.18 SE）で事前2 SE基準未達、今回は採用しない。固定L50/ZIP維持。実行中/未開始0・監視器終了。[最終回収結果・集計・検査](../2026-10-03_tf1-image-pinned-parallel/final_recovery_result.md)。元failed/原票/lockと以下の旧計画・判断は履歴として保持する。

**2026-10-03更新**: 時間診断2試合の回収・全再現検査が合格。[残り148件の新しい固定計画](../2026-10-03_tf1-resumption-plan/README.md)は外側1800秒・8カード/6時間・計19回。旧先頭12件を一度だけ取り込み、元160カード/順序/20 seed/統計を維持する。実行Notebookは未実装・追加対戦未開始。旧40×4の実行計画と不完了判定は履歴として保持する。以下は旧計画・回収の記録。

**TF1比較第1回の回収：12完走、13試合目で全試合時間上限停止（2026-10-02）**: defence-ai15保存版1はAPI error。335出力＋API4原本を回収、保存版/実4セル/CPU/Private/Internet Off/Input2点/固定計画/全SHAと12試合・6対を再検査成功。全体1時間7分41.7秒。
13試合目seed26100211/Red/BenchMark/通常Aが外側の試合全体600秒上限で停止。時刻1525秒まで物理進行、gzip4本の終了フッター・最終結果/metrics/manifest欠損。行動3秒制限とは別で、失敗試合の全時間/RSSは未検証。完走12戦の最大行動0.707257秒/RSS0.880627 GiB。
第1回残り28（失敗1＋未着手27）、全160の残り148。性能not_evaluable/part_integrity=incomplete_failed、次回開始条件未達。第2〜4回未開始、固定L50/ZIP/正式no_candidate_selected維持。
次は同カードの全試合時間・記録負荷の診断と、12完走を重複加算しない再開設計（Notebook未作成・未開始）。試合全体上限と行動3秒/RSS7.5GiBを区別する。原票は保持し、POST再送/単純な再実行不要。
[回収・停止地点・検査・再開候補](part1_recovery_result.md)。以下は回収前を含む履歴。

**最新状況**: 第1回40試合はdefence-ai15保存版1で17:25:32 JSTに開始済み。17:27:35 JST時点running/failureなし、完走数・結果は未回収。[開始原本・回収手順](launch_result.md)。以下は開始前に固定した計画と検証記録。

診断16試合の回収・検査済み状態d7b724fを変更前保存として、4分割40試合の自己完結Notebookと集計・回収・API開始検査を準備した。**この文書作成時点では新規実対戦未実行。** 実開始の記録はlaunch_result.mdへ追記する。

## 固定した比較

通常A/TF1は同一L50重み（SHA 0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d）、同じeager_dependency初期化・射撃条件。診断済み30 helperは全SHA一致で、新しい候補ロジック変更はない。変更したのは試合スケジュール・実行順を扱うNotebookと統計/回収/開始処理。

設計済みseed26100210〜29、赤青、H4/BenchMark、A/TF1、160試合を40ずつ4回。設計の全カード/順序を保持し、TF1先行の対でも検査方向は通常A→TF1。初変更前の物理/NN/観測/RNGを照合し、変更0なら全試合一致。標的変更後は異なる軌跡なので全試合一致を要求しない。全ゲート・自機観測弾target・targetのみ変更・原Fire承認・初回モデルロード込みPolicy+adapter3秒/RSS7.5GiB・原票全SHAを検査する。

第1回seed26100210〜14、第2回15〜19、第3回20〜24、第4回25〜29（すべて先頭261002）。CPU/Private/Internet Off/同Input defence-ai4保存版2とdefence-ai11保存版1。各回目安2〜4時間は診断からの見積もり、上限6時間/試合600秒。診断16試合を再実行・合算しない。

## 新しい成果物と検証

[第1回Notebook](../../kaggle_nb/notebooks/cpu_tf1_fresh_part1.ipynb)、同part2/3/4と各貼付4セル。固定計画[manifest.json](manifest.json)、実行手順[START_HERE.md](START_HERE.md)。

`verify_local.py`が成功。実ASRC/Ray/torchを起動せず、入力探索/展開/重みSHAの実コードと代用プロセスで全4セル×4回/160試合を走査。両実行順の対照合、process/gate/pair/budget/helper/3秒異常の停止保存、二重セル拒否を検査。4回の代用原票回収も同じSHA/Agent/結果の検査を通し、原票/helper/重み改ざんを拒否した。代用の飛行/ゲートは実測根拠にしない。

集計器は4回すべての回収が揃わない限りnot_evaluable。20 seed単位のSEを独立計算値と照合し、欠損/エラー/重複/NaN/旧seed/順序/重み/不正hashパスを拒否。正負2SEの境界、SE=0、相手/陣営別悪化の候補拒否を検証。API fixtureで403の自分全一覧による不存在確認、POST1回ガード/6h/保存設定・実4セル・版照合、古い事前照会/前回回収なしの拒否と同kernel保存版2更新を確認。[verification.json](verification.json)。

主指標はH4のTF1−A、赤青平均を20 seed単位で平均/SE化。正の差>=2SE（SE>0）かつ相手/陣営別の負の2SE悪化なしなら独立追試候補。SE=0の正の差は候補にせず、負なら悪化。探索から自動採用せず、旧結果を合算せず、途中スコアによる停止/seed追加もしない。

## 開始・回収の手順

`api.py --part 1`はGETのみ、`--launch`追加で1回開始する。各回partN_launch/post_once.lockが残ればPOST再送不要。新規defence-ai15保存版1を使い、次の回は同Notebookの保存版を順に更新。part2以降は前回までの回収報告・現在保存版/実4セル/設定/終了状態の照合が必要。

回収はfetch_kernel.pyでcpu_tf1_fresh_pN_...原票とAPI Notebook/metadata/ログを取得し、保存版・実セルを当該partに照合。`verify_results.py <run1> ... <runN> --output partN_recovery_report.json`で全回収済みrunを指定する。回収検査が成功しても全4回未完なら性能not_evaluableのまま。出力JSONは上書き禁止。不完全/失敗を完走へ変換せず、失敗原票を診断する。

固定plan_id: 3c160ed93b58719c6af4893a74381833aeb0dc839b55f12f0e7f8f3353779d84。固定L50/提出ZIP/正式no_candidate_selected維持。最終提出ZIPの初期化対策/オフライン検査とGPU NaN解明も残る。
