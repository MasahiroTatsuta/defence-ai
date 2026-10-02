# 全試合600秒超過の時間診断

**2026-10-03回収**: 計測あり1試合は完走したが、時間値measurement_secondsを除外し忘れた照合処理で停止。2試合目は未実行。時間値2項目を除く旧中断prefix一致を別途検査成功。元の失敗判定は保持。[回収結果・時間内訳・次の不足分](recovery_result.md)。以下は準備時の記録。

停止したseed26100211/Red/BenchMark/通常Aを、全記録を維持して2回実行する。[設計](DESIGN.md)、[残り148カードの再開条件](RESUMPTION_DESIGN.md)、[Notebook](../../kaggle_nb/notebooks/cpu_tf1_time_diagnostic.ipynb)、[貼付4セル](../../kaggle_nb/notebooks/cpu_tf1_time_diagnostic_cells.md)。変更前の状態と診断意図はf73f947へ保存した。

元helper30件はバイト一致。追加3件は入れ子の区間時間計測と診断検査のみ。固定L50、NN/LSTM、ミッション、射撃ゲート、行動3秒/RSS7.5GiBを維持する。外側の全試合上限のみ診断用1800秒、Notebook全体3時間。profiled_fullの後に元fallback_validate.pyでbaseline_fullを実行する。

旧中断ログの保存済み全prefix・初期RNGを両試合で照合し、2試合の全物理/観測/raw NN/ゲート/RNG/結果一致を検査する。時間計測値は一致対象から除く。計測ではPolicy/env.step/trace/adapterの入れ子をexclusive時間で集計する。記録を省略した実験ではないため、記録なしの場合の速度向上を断定しない。

ローカル検査は成功。区間時間の二重加算防止/例外時復元、元処理の呼出順・行動/RNG維持、中断prefixと改ざん拒否、4セル/代用2プロセス、失敗時停止・再実行拒否、API POST1回/保存版・設定・実セル照合を確認した。実ASRC/Ray/torchはローカルで起動していない。検査結果は[verification.json](verification.json)、[api_verification.json](api_verification.json)。

Kaggleは新規defence-ai16、CPU/Private/Internet Off、Input defence-ai4保存版2 Outputとdefence-ai11保存版1 Outputの2点。事前照会で両入力の版/complete、新規16が認証付き自分の全一覧にないことを確認した。実開始・最新状態は[開始記録](launch_result.md)に記録する。

診断2試合は性能標本0。元160戦は12完走のままnot_evaluableで、残り148の再開Notebookは未実装・未開始。固定L50/提出ZIP/正式no_candidate_selectedを維持する。実対戦での同条件完走・時間内訳・全原票一致は回収前には未確認。
