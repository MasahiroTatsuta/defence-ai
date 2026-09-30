# 第2回の回収結果（2026-10-01）

defence-ai12保存版2の第2回40戦/20対が完走し、全原本の再検査に成功した。
エラー0、3時間4分31秒。第1〜2回の計88戦/44対を確認済み、残りは第3〜4回の80戦。
全4回の回収照合前は性能 `not_evaluable`、固定L50/提出ZIPを維持する。

## 実行と回収

- Kernel: `masahirotatsuta/defence-ai12`、保存版2、Private・CPU・Internet Off。API sessionは `complete`。
- run ID: `cpu_b42_l50_p2_20260930T130629Z_9b6486`。
- plan ID: `d06b6cbdce0506f2183889f6388567dec5ea2e83d2ec85096d72961e606787c2`。
- 本評価seed26093015〜19、2候補×H4/BenchMark×赤青の40戦。疎通・引継ぎ戦はない。
- 実行時間11,071.493秒（3時間4分31秒）。6時間上限内。
- 全681出力136,056,279 bytes＋API4原本を取得。API一覧・回収目録・実ファイルの全件一致を確認。
- API保存版2/実Notebookは回収前後で一致し、実4セルSHAは事前準備版・開始時の保存原本とも一致。
- API `lastRunTime` は2026-09-27を返すため鮮度判定に使わず、保存版・実セル・第2回run ID・計画SHA・全原本SHAを照合。

取得には `kaggle_nb/fetch_kernel.py` の認証・API取得関数を使用した。
署名URLを含む一覧キャッシュは一時領域に置き、Gitへ保存していない。
ログ/設定/コード原本は `recovered/<run ID>/`、zip/重み/pycは
`checkpoints/2026-09-30_b42-l50-fresh/<run ID>/` に分離して保存した。
保存先/サイズ/SHAは [part2_recovery_inventory.json](part2_recovery_inventory.json)、実測値は
[part2_recovery_report.json](part2_recovery_report.json)。保存済み原本を上書きしていない。

## 検査結果

今回OutputのPythonを実行せず、固定ローカル検査器で再検査した。
全コード・評価環境・H4/BenchMark・入力3重み・実行したL50/B42のAgent/重み・固定ZIPのSHAを照合。
A26は入力目録に残るだけで今回の対戦へ含めていない。

全40カードの結果/順序/seed/陣営/相手/候補、30,966フレームの行動/機体/ミサイル、
判断ログ、発射数/残弾、20対の配置/設定/乱数一致を確認した。
自軍30,926行動、最大行動0.528856秒、初回最大0.426484秒。
相手側を含む最大行動も0.528856秒、最大RSS950,026,240 bytes（約0.885 GiB）。
行動例外0、初回モデル未ロード・計測内モデルロード、最大4コア/3秒/7.5 GiB条件を確認した。
既知metadata依存警告付き環境と一致。最終提出適合を新たに認定するものではない。

第1回805原本の保存整合も再検査し、両回の88カードが固定計画の先頭88件と完全一致することを確認した。
重複/欠損なし、疎通8＋本評価80戦/44対。進捗だけを [progress_after_part2.json](progress_after_part2.json) に保存。
途中平均スコア・対応差・候補選定は計算していない。旧132カード・再現戦・疎通8戦を本評価へ加算しない。

ローカルでは標準ライブラリによるログ/SHA解析のみ。実torch/Ray/ASRC/TensorFlowは起動していない。

## 次の実行

次は準備済み [第3回Notebook](../../kaggle_nb/notebooks/cpu_b42_l50_part3.ipynb) /
[貼付4セル](../../kaggle_nb/notebooks/cpu_b42_l50_part3_cells.md)。seed26093020〜24の40戦、目安2〜4時間/全体6時間上限。
同じdefence-ai12、Private・CPU・Internet Off、Inputは **defence-ai4保存版2 Output＋defence-ai11保存版1 Output**。
新規Dataset/第1〜2回Outputの追加は不要。第1〜2回の再実行は不要。
第3回Notebook/貼付4セル/固定計画/構文の一致は確認済み、実Kaggle第3回は未実行。

各回の成功・失敗を回収し、第3回の原本照合後に第4回へ進む。
全168戦/84対の原本照合後にだけ20 seed単位の対応差とSEで判定する。
途中成績による打切り・追加・採用なし。候補が出ても独立追試が必要で、固定提出ZIPは変更しない。
