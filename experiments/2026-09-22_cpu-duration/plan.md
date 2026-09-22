# 6時間学習と短時間学習のCPU比較

CPU (Accelerator None)、Internet On。**新しいNotebook**で4セルをインポートしてSave & Run All。
Inputは以下の3つ。defence-ai2の出力を使うため、実行用は新規Notebookにする。

- `masahirotatsuta/asrc-simulator-dist`
- `masahirotatsuta/defence-ai2` 保存版4のOutput（Learner-50）
- `masahirotatsuta/defence-ai` 保存版30のOutput（Learner-2）

GPU不要。GitHub Secret・push不要。重みはInputからSHA256で照合して読む。
実際にCPU8戦を完走した評価ソースとH4をNotebookに同梱し、Input内のcloneや回収フォルダに依存しない。
重み・Base64・大量の個別ソースハッシュは埋め込まない。Notebookは生成時に1MB未満を検査する。

6時間モデルと短時間モデルの各々をBenchMark/H4相手に赤青各10戦、合計80戦。
最初の8戦で全条件の疎通を確認し、そのまま均等に追加する。各条件20戦の探索評価であり最終採用試験ではない。
短時間モデルも今回再測定する。異なる学習runの比較であり、同一runの途中と最終の比較ではない。
各試合は別プロセス、逐次実行。平均・標本SE・両陣営成績と長短モデル差を保存する。
差が2 SE超でも独立追試前に採用しない。H4は比較基準のまま。

前回の8戦24分から約3〜5時間を目安とするが試合長で変動する。
全体8時間、1戦10分の外側監視。期限11分前から次戦を開始せず途中結果を残す。
時間切れ・行動エラーは成功扱いしない。3秒/7.5 GiBの評価制約は維持する。
各戦の結果・時間・RSS、集計を保存。最終のオフライン提出確認は別途必要。
