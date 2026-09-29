# defence-ai9保存版1：準備環境の誤選択を回収・修正（2026-09-29）

**私たちのInput選択処理の不備で、再開Notebookの最初の準備セルが停止した。**
実行ID `cpu_weights_resume_20260929T120150Z_bdf457`、保存版1、CPU・Internet Off。
環境復元・33戦の引継ぎ・新しい対戦は未開始。前回の検証済み33戦は無傷で、性能実績は増えていない。
frozen modulesのDebugger warningはこの停止の原因ではない。

## 根拠

fetch_kernel.pyで全44ファイル（9,246,263 bytes）、実Notebook、メタデータ、実行ログを回収した。
実行した4セルは変更前6cb826eと一致。summaryはfailed・matches=[]・error_matches=0。
コピーされたpayload全体はdefence-ai8保存版2 Outputと一致し、SubmissionAgent/model.pthはB42だった。
準備用defence-ai4のpayloadには、この展開済みSubmissionAgentはない。
[SHAと保存先](input_error_inventory.json)、原本は `recovered/cpu_weights_resume_20260929T120150Z_bdf457/`。
重み/ZIP/pycは対応するcheckpoints配下に保存した。

旧コードはbundle_manifest.jsonのstatus/ZIP SHAが一致する候補の先頭を選んでいた。
defence-ai8の出力にも元の目録をコピーしているため、複数Inputを探索した順序次第で実行済みpayloadを選んでしまう。
そのpayloadに含まれるSubmissionAgentへZIPを重ねて展開しようとして、既存ディレクトリ禁止の保護でFileExistsErrorとなった。

## 修正（revision 3）

select_runtime_bundle.pyで次を満たす準備bundleを一意に選ぶ。

- 目録のstatus・ZIP SHA・source_run・全ファイルの期待SHA一覧が固定SPECと一致する。
- runtime.tar.gzと提出候補ZIPが存在する。
- payloadに展開済みSubmissionAgent/CpuCheckpointが存在しない。

コピー前の既存の各ファイルSHA検査、runtime復元時のアーカイブSHA検査、ZIP SHA検査は維持した。
適合候補が0件または複数なら候補ごとの理由を表示して停止する。既存Agentの上書き禁止は解除しない。
選択したInputと除外理由をコピー前にsummaryへ保存し、Notebook出力にも選択先を表示する。

## 検証と再実行

軽量テストで、defence-ai8の目録を先に返すと旧セルが同じFileExistsErrorになることを再現した。
修正版は両方の探索順で準備bundleを選び、アーカイブ欠損・展開済みAgent・候補重複を拒否する。
4セル/実33戦の再検査/新規99戦の対戦代用/再現ゲート・異常停止の回帰検証も成功。
検証コマンドは `.venv/bin/python experiments/2026-09-29_cpu-weight-resume/verify_local.py`。
実torch/Ray/ASRC/TensorFlowはローカル未起動。実Kaggle再実行とミサイル記録修正の実確認は未完了。

同じ [cpu_weight_resume.ipynb](../../kaggle_nb/notebooks/cpu_weight_resume.ipynb) をrevision 3へ更新。
**既存defence-ai9へ再インポートし、同じInput3点・CPU・Internet Offで新しいSave & Run All。**
ZIP/Datasetの作り直しは不要。先頭で失敗カードの再現確認を行い、33戦引継ぎ＋残り99戦、目安6〜8時間・上限8時間は維持する。
