# 第4回の回収結果（2026-10-01）

defence-ai12保存版4の最後の40戦/20対を回収し、全原本の再検査に成功した。
エラー0、2時間54分4秒。通信制限は解消し、開始済みの保存版4から取得した。
新しいSave & Run Allや重複対戦は行っていない。

## 実行と回収

- Kernel: `masahirotatsuta/defence-ai12`、保存版4、Private・CPU・Internet Off。API sessionは `complete`。
- run ID: `cpu_b42_l50_p4_20261001T003312Z_6c3406`。
- plan ID: `d06b6cbdce0506f2183889f6388567dec5ea2e83d2ec85096d72961e606787c2`。
- 本評価seed26093025〜29、L50/B42 × H4/BenchMark × 赤青の40戦。疎通・引継ぎ戦はない。
- 実行時間10,443.550秒、6時間上限内。
- 全681出力123,806,777 bytes＋API4原本を取得。API一覧・回収目録・実ファイルが全件一致。
- 回収前後の保存版/実Notebookが一致。実4セルはローカル準備版と開始時requestのコードに一致。
- 開始時保存metadataと回収時の版/入力2点/Private/CPU/Internet Offも一致。
- API `lastRunTime` は2026-09-28を返すため鮮度根拠に使わず、版/実セル/run ID/計画SHA/全原本SHAで照合した。

`kaggle_nb/fetch_kernel.py` の認証・API取得関数で回収した。
署名URLを含む一覧キャッシュは一時領域に置き、Gitには保存していない。
ログ/設定/コード原本は `recovered/<run ID>/`、zip/重み/pycは
`checkpoints/2026-09-30_b42-l50-fresh/<run ID>/` に分離した。
保存先/サイズ/SHAは [part4_recovery_inventory.json](part4_recovery_inventory.json)、実測値は
[part4_recovery_report.json](part4_recovery_report.json)。既存原本は上書きしていない。

## 検査結果

今回Outputの任意Pythonを実行せず、固定ローカル検査器 `recover_part.py` で再検査した。
全コード/環境/H4/BenchMark/入力重み/実行したAgent/固定ZIP/SHA/出所を照合。
全40カードの順序/seed/陣営/相手/候補/結果、27,316フレームの物理/行動/判断ログ、
発射数/残弾、20対の配置/設定/乱数一致を確認した。

自軍27,276行動、最大行動0.474695秒、初回最大0.431961秒。
相手側を含む最大行動も0.474695秒、最大RSS948,781,056 bytes（約0.884 GiB）。
行動例外0、初回モデル未ロードと3秒計測内ロード、最大4コア/3秒/7.5 GiBを確認した。
既知metadata依存警告付き環境と一致。最終提出適合の認定は別途必要。

ローカルでは標準ライブラリによるログ/SHA解析だけを実行し、実torch/Ray/ASRC/TensorFlowは起動していない。
全4回の正式集計と判断は [final_result.md](final_result.md)、全原本の検査台帳は
[final_verification_report.json](final_verification_report.json) に記録した。
