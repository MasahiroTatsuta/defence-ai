# TF1比較・第1回40試合の開始（2026-10-02）

2026-10-02 17:25:32 JST、APIから [defence-ai15](https://www.kaggle.com/code/masahirotatsuta/defence-ai15) 保存版1を1回開始した。17:25:36時点running。kernel136755213。実装・検証の保存コミットはff0aed4、変更前保存はd7b724f。完走数・性能結果は未回収。

- 未使用seed26100210〜14、赤青、H4/BenchMark、通常A/TF1、40試合/20対。第2〜4回は未開始。
- 保存metadataのCPU/Private/Internet Off/TPU Off・同Input defence-ai4保存版2/defence-ai11保存版1・実保存4セルSHAを固定ローカルNotebookへ照合成功。開始直前にInputの現在版とcomplete、自分の全Notebook一覧に新規15がないことを再確認。
- 実行要求sessionTimeoutSeconds21600（6時間）。固定Notebookで各試合600秒、初回モデルロード込みPolicy+同step候補計算3秒、RSS7.5GiBを検査する。目安2〜4時間は診断実測からの見積もり。
- plan_id `3c160ed93b58719c6af4893a74381833aeb0dc839b55f12f0e7f8f3353779d84`。
- request SHA `48b7c37db6bd52ce4819e3dd6c896b8062438e6d7403cda1a43e86198002359d`。
- [開始報告](part1_launch/launch_report.json)、[実保存metadata](part1_launch/saved-metadata.json)、[実保存Notebook](part1_launch/saved-notebook.ipynb)、[状態照会](part1_launch/latest-status.json)。

4回のNotebookと代用160プロセス・原票改ざん/異常停止・20 seed単位SE・悪化/SE=0・API二重開始防止/保存版2更新の軽量検査成功。診断済みhelper30件・Agent/重み/射撃条件は同じ。ローカルASRC/Ray/torchを起動していない。軽量検査のpassedを今回40試合の完走と扱わない。

post_once.lock保持、追加Import・Save & Run All・POST再送不要。受理不明でも再送せずGETで同保存版を調べる。次は保存版1の終了後、fetch_kernel.pyで成功/失敗とも `cpu_tf1_fresh_p1_...` 原票・実Notebook/metadata/ログを回収し、固定計画と全SHA/全40試合/20対を再検査する。

第1回回収は `verify_results.py <run1> --output part1_recovery_report.json`。成功しても性能not_evaluable。第2回は同defence-ai15の保存版2、api.py --part 2 --launchで開始可能だが、第1回回収報告・保存版1のコード/設定/終了状態が一致するまで拒否する。第3回前にはrun1/run2、第4回前にはrun1/run2/run3を回収検査し、前回報告を累積して保存する。

全160試合の回収前に候補選定しない。H4の正の対応差2SE以上（SE>0）、相手/陣営別悪化なしなら独立追試候補であり、探索から正式採用しない。旧結果・診断16試合を合算しない。固定L50/提出ZIP/正式no_candidate_selectedを維持する。
