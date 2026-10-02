# TF1診断の回収・原票検査（2026-10-02）

**defence-ai14保存版1の16試合を回収し、固定検査に合格。エラー0。** 実行時間39分51.7秒、最大行動0.328077秒、最大RSS0.892315 GiB。TF1は8試合中7試合で計15判断の標的を変更した。性能改善や候補採用は未確定で、固定L50/提出ZIP/正式no_candidate_selectedを維持する。

## 出所・回収範囲

- [Kaggle](https://www.kaggle.com/code/masahirotatsuta/defence-ai14)、kernel136744924、保存版1。API状態complete/failureなし、実保存4コードセルSHAと固定ローカルNotebookが一致。CPU/Private/Internet Off/TPU Off、Input defence-ai4保存版2/defence-ai11保存版1の2点が開始記録と一致。
- run `cpu_tf1_diagnostic_20261002T063814Z_d8e798`。plan `a1faae023eb132ccdc4dcd5baeee419dbbd6f19fee3966886cafe122c61f9931`。
- `kaggle_nb/fetch_kernel.py`で423出力のうち__pycache__15件を除く408件とNotebook/metadata/ログ原本4件を回収。合計62,377,556 bytes（62.38MB）。再実行・新規POSTなし。開始時のartifact_inventory.jsonは開始スナップショットとして保持し、今回の回収原票はrecovery_inventory.jsonで管理する。
- [全回収原票](recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798/summary.json)、[SHA/サイズ一覧](recovery_inventory.json)、[API終了状態・一覧](recovery_checks/)、[検査結果](recovery_verification.json)、[対別集計CSV](diagnostic_pairs.csv)。重みやgzip原票はローカル保持、Gitへ入れない。

## 再検査の内容

`.venv/bin/python experiments/2026-10-02_target-fallback-implementation/verify_recovery.py` 成功。回収helperを固定SHAで確認してから標準ライブラリの検査器を使用。ローカルASRC/Ray/torch起動なし。文書リンク検査と新規編集の差分検査も成功。回収した配布ソース/実行ログに既存の末尾空白・空行があり、原本SHAを保つため整形していない。

固定manifest/全helper/base/Agent/重み/各試合全ファイルSHAと実結果のscore/勝敗/制限を照合。重みInputはZIPではなくweights_inputディレクトリで、manifestとL50/A26/B42の3 SHA/サイズを確認。学習や重みロードをローカルで行っていない。

通常Aの選択4条件は旧原票anchorに一致。候補機会はC01/C02/C03/C04=2/0/1/30、計33判断で、自機観測missile.targetと物理ログの照合も実環境で成功した。TF1は全8対の最初の変更前に物理/観測/raw NN/RNGが一致。C02は変更0で全試合一致。他7対は変更後に異なる軌跡を取り、全試合一致を要求しない。

TF1の全変更でtarget以外不変、同じ射撃ゲート/自機交戦標的除外/距離とindex順が成立し、原deployのFire承認を確認。追加距離計算0、NN/LSTM/重み/射撃間隔/回避/承認待ち設定変更なし。全判断のcommand基準射撃履歴を独立再構成し、観測弾targetと真値を事後照合。真値を方策入力へ使っていない。

全16試合で初回ロードを含むPolicy時間+同step候補計算の保守的合計が3秒内、RSS7.5GiB内、キュー欠損0。最大0.328077秒/0.892315 GiB。今回の診断アダプタ/固定重みの制限確認であり、最終提出ZIPの適合確認ではない。環境の既知metadata依存衝突（tensorflowとnumpy/typing-extensions）はenvironment.jsonに記録済みで、今回新規に変更していない。

## 対別診断（性能標本へ加算しない）

|条件|通常Aの機会|TF1の標的変更|実発射 A→TF1|勝敗 A→TF1|スコア A→TF1|
|---|---:|---:|---:|---|---|
|C01 / 26093027 / Red / H4|2|2|10→8|win→win|0.69458→0.70305|
|C02 / 26093025 / Red / H4|0|0|8→8|loss→loss|0.27000→0.27000|
|C03 / 26093026 / Red / H4|1|1|12→9|win→win|0.82500→0.79033|
|C04 / 26093026 / Blue / H4|30|4|7→8|loss→loss|0.26667→0.27857|
|fresh / 26100200 / Red / H4|2|1|12→13|loss→win|0.27000→0.72200|
|fresh / 26100200 / Blue / H4|19|5|11→10|win→loss|0.78182→0.27500|
|fresh / 26100200 / Red / BenchMark|1|1|3→4|loss→loss|0.26842→0.26842|
|fresh / 26100200 / Blue / BenchMark|8|1|11→8|draw→win|0.50000→0.79881|

標的変更15判断を追加15発とは扱わない。元軌跡の33機会もTF1で33回変更する予測ではない。初変更から追跡/行動/交戦が変わるため、Fireや実発射の最終総数の差はその後の全軌跡の結果を含む。

新seed26100200のH4戦では赤側loss→win、青側win→loss。探索に必要な性能の根拠は不足しており、この赤青を独立多数seedや非劣性証明へ変換しない。過去から選んだ4条件と新seed1条件の診断で、性能標本追加0・auto_adopt=false。

## 次の作業

固定診断が合格したため、設計済み未使用20 seed（26100210〜29）、赤青・H4/BenchMark・A/TF1の160試合比較を4分割40試合で実行するNotebookを準備する。20 seed単位の対応差/SE、正の2SE基準と相手/陣営別悪化を検査し、候補選定後は独立追試が必要。**160試合のNotebook作成・開始は本回収では行っていない。** 診断16試合の再実行不要。最終提出ZIPの初期化対策/オフライン検査、GPU NaN解明も残る。
