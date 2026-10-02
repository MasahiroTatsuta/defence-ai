# baseline 1試合の開始記録

開始前にNotebook・固定計画・元30 helper一致・回収/実原票/セル/API検査をコミット保存する。CPU/Private/Internet Off、入力defence-ai4保存版2＋defence-ai11保存版1。新規defence-ai17保存版1にPOST1回だけ送信する。

開始の原本は `api_launch/launch_report.json`、`response.json`、`saved-metadata.json`、`saved-notebook.ipynb`、`session-status.json` に保存する。`post_once.lock` をPOST前に作り、通信中断でも再送しない。保存された4コードセル・版・CPU/Private/Internet Off・Input2点を読戻し照合する。

目安15〜30分（未実測）、試合全体30分/Notebook3h上限。seed26100211/Red/BenchMark/通常Aを元コードで1試合のみ実行する。行動3秒/RSS7.5GiB、性能加算0。

終了後は `kaggle_nb/fetch_kernel.py --slug defence-ai17 --include '^cpu_tf1_baseline_'` で成功/失敗原票と保存ソース/metadataを回収する。固定plan/全SHAとAPI実保存4セル/版/設定を照合し、完了なら `verify_results.py <run-directory> <output.json>` で旧prefix・計測ありの全原票SHA一致とローカルの直接全比較を検査する。失敗を完了扱いしない。追加Import/Save & Run All/POST再送は不要。
