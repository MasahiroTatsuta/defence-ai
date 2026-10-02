# baseline 1試合の開始記録

2026-10-03 **01:48:21 JST**、新規 [defence-ai17](https://www.kaggle.com/code/masahirotatsuta/defence-ai17) 保存版1/kernel136806144にPOST1回で開始。01:48:24 JST時点running、保存実4セルSHA/CPU/Private/Internet Off/TPU Off/Input2点を読戻し照合済み。

変更前保存f94ab0b、開始前の実装・固定計画・元30 helper一致・回収/実原票/セル/API検査保存ec454f6。Input defence-ai4保存版2＋defence-ai11保存版1のcompleteと、新規17が認証付き自分の全一覧にないことを開始前に確認した。

固定計画ID `d97bcbfe68a75bce8142845077f4354859ca27eff0c7c39f2c00796e201091e8`。比較元はdefence-ai16保存版1のprofiled_full完走原票。元ノートのfailedを維持し、今回の実baselineの完走/全一致は回収前には未確認。

01:49:11 JSTの起動再照会もrunning、failureMessage空、Output0ファイル/ログ0 bytes。これは起動時点の状態で、完走確認ではない。

開始の原本は `api_launch/launch_report.json`、`response.json`、`saved-metadata.json`、`saved-notebook.ipynb`、`session-status.json` に保存する。`post_once.lock` をPOST前に作り、通信中断でも再送しない。保存された4コードセル・版・CPU/Private/Internet Off・Input2点を読戻し照合する。

目安15〜30分（未実測）、試合全体30分/Notebook3h上限。seed26100211/Red/BenchMark/通常Aを元コードで1試合のみ実行する。行動3秒/RSS7.5GiB、性能加算0。

終了後は `kaggle_nb/fetch_kernel.py --slug defence-ai17 --include '^cpu_tf1_baseline_'` で成功/失敗原票と保存ソース/metadataを回収する。固定plan/全SHAとAPI実保存4セル/版/設定を照合し、完了なら `verify_results.py <run-directory> <output.json>` で旧prefix・計測ありの全原票SHA一致とローカルの直接全比較を検査する。失敗を完了扱いしない。追加Import/Save & Run All/POST再送は不要。
