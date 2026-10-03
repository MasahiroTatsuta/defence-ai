# 計測なしbaseline 1試合の準備

**2026-10-03回収完了**: defence-ai17保存版1は正常終了、1完走・エラー0。計測ありと全原票/初期RNG/設定/結果が一致し、直接比較も全試合一致。対戦本体9分23.8秒、全体13分49.5秒、行動最大0.388204秒/RSS0.884789 GiB。診断2試合の検査完了、性能標本0。[回収・検査・次の再開条件](recovery_result.md)。以下は回収前を含む履歴。

**2026-10-03 01:48 JST開始**: defence-ai17保存版1/kernel136806144、01:49:11 JST時点running。保存実4セル/設定/Input2点を照合済み。実完走・全一致は未回収。[開始原本と次の回収](launch_result.md)。以下は準備時の記録。

停止していた2試合目だけを実行する。[設計](DESIGN.md)、[Notebook](../../kaggle_nb/notebooks/cpu_tf1_baseline_diagnostic.ipynb)、[貼付4セル](../../kaggle_nb/notebooks/cpu_tf1_baseline_diagnostic_cells.md)。変更前状態・診断意図はf94ab0bへ保存した。

元30 helperとAgent/固定L50/NN/LSTM/ミッション/射撃ゲート/全原票記録は一致。追加 `baseline_verify.py` は照合のみで、実対戦は元 `fallback_validate.py`。外側1800秒、行動3秒/RSS7.5GiB/adapter0.25秒、Notebook全体3hを維持する。

回収済みprofiled_fullの全100成果物のSHA/サイズ/出所、完走原票と制限を再検査して、全4ストリームのSHA/行数・初期RNG/設定・結果を固定した。fallbackの最上位adapter_seconds/measurement_secondsだけを除外する。他の時刻・行動・ゲート・弾・観測・RNGは一致対象。旧中断の保存済みprefixも同時に検査する。

実原票の全fallbackストリームで時間値2項目を変更してもSHAが一致すること、NN/時刻/判断/RNG変更、行数の欠損/追加、結果/初期RNGの変更、NaNを拒否することをローカル検査した。4セル/代用1プロセスで設定と異常時停止・原票保持・重複セル拒否を確認した。回収検査器は実原票を複製したfixtureで、固定ハッシュ/直接の全試合比較とfailed/原票SHA不一致拒否を確認する。これらは新しい実baselineの完走や提出互換性を保証するものではない。

検査記録は [verification.json](verification.json)、[回収検査器のfixture](recovery_checker_verification.json)、[API fixture](api_verification.json)。ローカルでシミュレータ/Ray/torchは起動していない。

新規defence-ai17保存版1、CPU/Private/Internet Off。Inputはdefence-ai4保存版2＋defence-ai11保存版1のOutput。比較ハッシュをNotebookに同梱するため新たな入力追加は不要。開始前にAPIで入力版/completeと新規slugの不存在を確認し、POST1回のlock・保存実4セル/設定の読戻し照合を行う。実開始状況は [開始記録](launch_result.md)。目安15〜30分は先行計測からの見積もり。

回収後は版/セル/全SHAに加え、今回のbaseline原票と既存profiled原票を直接全比較する。別ホストでの1対比較のため時間差を純粋な計測器負荷や旧600秒停止の原因とは断定しない。元16保存版1のfailed/原票/lockを保持する。今回の新規実行は1試合、合わせて診断2試合、性能標本0。本評価12完走/残り148のnot_evaluable、固定L50/ZIP/正式no_candidate_selectedを維持。残り148の再開は今回の回収合格後に計画を固定する。
