# 時間診断2試合の開始記録

CPU/Private/Internet Off、入力はdefence-ai4保存版2/defence-ai11保存版1のOutput。API事前照会で版/completeと新規defence-ai16の不存在を確認。開始前にNotebook・helper・固定計画・ローカル検査をコミット保存する。

開始状況の原本は `api_launch/launch_report.json`、実保存Notebook/metadata/statusは同ディレクトリに保存する。単一POSTの前に `post_once.lock` を作り、通信中断でも再送しない。保存実4セル/CPU/Private/Internet Off/Input2点を読戻し照合する。

計2試合、目安30〜60分（未実測の見積もり）、各試合30分/全体3時間上限。実完走数・時間内訳・旧中断prefixとの一致は回収後に確認する。診断は性能標本0、残り148カードの再開は未開始。

終了後は `kaggle_nb/fetch_kernel.py` で同保存版1の成功/失敗原票とAPI実保存ソース/metadataを回収する。実版/4セル/全SHAを照合し、完了なら `verify_results.py` で2試合・旧中断prefix・2試合全再現・計測値を検査する。失敗なら完了扱いせずprogress/profile/原票を診断する。追加Import/Save & Run All/POST再送は不要。
