# 第3回の回収結果（2026-10-01）

defence-ai12保存版3の第3回40戦/20対が完走し、全原本の再検査に成功した。
エラー0、3時間28分14秒。第1〜3回の計128戦/64対を確認済み、残りは第4回の40戦。
全4回の回収照合前は性能 `not_evaluable`、固定L50/提出ZIPを維持する。

## 実行と回収

- Kernel: `masahirotatsuta/defence-ai12`、保存版3、Private・CPU・Internet Off。API sessionは `complete`。
- run ID: `cpu_b42_l50_p3_20260930T162852Z_6013d3`。
- plan ID: `d06b6cbdce0506f2183889f6388567dec5ea2e83d2ec85096d72961e606787c2`。
- 本評価seed26093020〜24、2候補×H4/BenchMark×赤青の40戦。疎通・引継ぎ戦はない。
- 実行時間12,494.163秒（3時間28分14秒）。6時間上限内。
- 全681出力141,648,133 bytes＋API4原本を取得。API一覧・回収目録・実ファイルの全件一致を確認。
- API保存版3/実Notebookは回収前後で一致し、実4セルSHAは事前準備版・開始時の保存原本とも一致。
- API `lastRunTime` は2026-09-28を返すため鮮度判定に使わず、保存版・実セル・第3回run ID・計画SHA・全原本SHAを照合。

取得には `kaggle_nb/fetch_kernel.py` の認証・API取得関数を使用した。
署名URLを含む一覧キャッシュは一時領域に置き、Gitへ保存していない。
ログ/設定/コード原本は `recovered/<run ID>/`、zip/重み/pycは
`checkpoints/2026-09-30_b42-l50-fresh/<run ID>/` に分離して保存した。
保存先/サイズ/SHAは [part3_recovery_inventory.json](part3_recovery_inventory.json)、実測値は
[part3_recovery_report.json](part3_recovery_report.json)。保存済み原本を上書きしていない。

## 検査結果

今回OutputのPythonを実行せず、固定ローカル検査器で再検査した。
全コード・評価環境・H4/BenchMark・入力3重み・実行したL50/B42のAgent/重み・固定ZIPのSHAを照合。
A26は入力目録に残るだけで今回の対戦へ含めていない。

全40カードの結果/順序/seed/陣営/相手/候補、32,826フレームの行動/機体/ミサイル、
判断ログ、発射数/残弾、20対の配置/設定/乱数一致を確認した。
自軍32,786行動、最大行動/初回行動0.577387秒。
相手側を含む最大行動も0.577387秒、最大RSS951,975,936 bytes（約0.887 GiB）。
行動例外0、初回モデル未ロード・計測内モデルロード、最大4コア/3秒/7.5 GiB条件を確認した。
既知metadata依存警告付き環境と一致。最終提出適合を新たに認定するものではない。

第1〜2回1,490原本の保存整合も再検査し、3回の128カードが固定計画の先頭128件と完全一致することを確認した。
重複/欠損なし、疎通8＋本評価120戦/64対。進捗だけを [progress_after_part3.json](progress_after_part3.json) に保存。
途中平均スコア・対応差・候補選定は計算していない。旧132カード・再現戦・疎通8戦を本評価へ加算しない。

ローカルでは標準ライブラリによるログ/SHA解析のみ。実torch/Ray/ASRC/TensorFlowは起動していない。

## 次の実行

次は準備済み [第4回Notebook](../../kaggle_nb/notebooks/cpu_b42_l50_part4.ipynb) /
[貼付4セル](../../kaggle_nb/notebooks/cpu_b42_l50_part4_cells.md)。seed26093025〜29の40戦、目安2〜4時間/全体6時間上限。
同じdefence-ai12、Private・CPU・Internet Off、Inputは **defence-ai4保存版2 Output＋defence-ai11保存版1 Output**。
新規Dataset/過去回Outputの追加は不要。第1〜3回の再実行は不要。
第4回Notebook/貼付4セル/固定計画/構文の一致は確認済み、実Kaggle第4回は未実行。

第4回の成功・失敗を回収し、全168戦/84対の原本を照合した後にだけ20 seed単位の対応差とSEで判定する。
保存済み原本から最終検査用runディレクトリを作るときは、各回inventoryの `stored` とSHAを使い、
`checkpoints/` 側のzip/重み/pycも一時領域の元の相対パスへ戻して `verify_results.py` に4ディレクトリを渡す。
原本や固定検査器を変更せず、旧結果・再現戦・疎通を本評価へ混ぜない。
途中成績による打切り・追加・採用なし。候補が出ても独立追試が必要で、固定提出ZIPは変更しない。
