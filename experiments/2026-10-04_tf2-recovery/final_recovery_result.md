# TF2全184試合の回収完了：今回は採用しない

全26 jobの診断24試合＋本比較160試合、184試合/比較80対を回収・独立再検査した。
前回以降の追加はjob23〜26の32試合/16対。今回の対戦エラー0、実行中/未開始0。
独立再検査終了: 2026-10-04 18:32:20 JST。監視器の原票検査終了は2026-10-04 18:15:06 JST。

| 相手 | 通常A平均 | TF2平均 | 対応差 | SE | 差/SE |
|---|---:|---:|---:|---:|---:|
| H4 | 0.609136 | 0.634192 | +0.025056 | 0.025700 | 0.975 |
| BenchMark | 0.605008 | 0.614083 | +0.009075 | 0.023479 | 0.386 |

通常Aは固定L50の元行動、TF2は同じ重みへ共有味方弾の同標的除外を使うtarget fallbackを適用した実験候補。
主指標の対H4対応差+0.025056/SE0.025700＝0.975 SEは、事前固定した正の2 SE基準を満たさない。
対BenchMarkも0.386 SE。相手/陣営の負の2 SE悪化フラグなし。
平均の上昇だけから改善確定とせず、独立追試候補なし/no_candidate_selected、TF2は今回は不採用。
固定L50/現行Agent/提出ZIPを維持し、自動採用・新規学習・追加対戦・今回の手動POSTは行っていない。
前回TF1とはseedが異なるため、両実験の平均値だけからTF1/TF2の直接優劣を決めない。

## 測定と検算

seed26100410〜29×赤青×H4/BenchMark×A/TF2の全160カード/80対を重複・欠損なく照合。
各相手/variantは40試合。陣営を平均した20 seedの対応差を標本とし、160試合を独立160標本に変換しない。
平均・標本分散・SEをsumと平方偏差から別計算し、元集計の全group/相手/陣営別SE・勝敗数と1e-12許容内で一致。
診断24件と旧TF1評価を性能へ加算しない。

[最終集計](final_aggregate.json) / [全検査・独立算術](final_recovery_verification.json) /
[試合別160件CSV](final_match_scores.csv) / [相手別20 seedの対応差CSV](final_seed_differences.csv)。

## 回収・環境・原票の照合

新規25 NotebookはAPI complete、実保存版1/保存4セル/旧dockerImage/CPU/Private/Internet Off/TPU Off/Input2点をGET照合。
新規182試合の回収対象6,074成果物/1,153,202,601 bytes（bytecode cacheを除く）の全SHA/サイズを再検査。
元defence-ai38の126原本から2完走診断を一度だけ再利用し、新規成果物数・性能へ重複加算しない。
元38のAPI error/summary failed/error1/原票/POST lockは保持。旧Notebook全体を成功へ書き換えない。
環境fingerprint/元30 helper/追加4 helper/Agent/固定L50/提出ZIP/全入力重みを照合。
全184試合の結果・物理/NN/観測/RNG/行動/射撃履歴/共有側録と、全診断対・全比較80対を既存検査器で独立再検査した。
読取りは保存TF1の全再現、動作診断は保存Aの再現・初変更前一致・targetだけ変更、比較は初期状態/NN/RNG/初変更前一致を確認。
共有UUID/track_ids/鮮度/死亡射手の生存弾も検査成功。元TF1/Aとの全再現照合では、正規化済み全4ストリームから事前宣言した時間2値だけを除外する。生UUIDの綴りはlabel/参照共有関係で照合し、実UUIDの対応は同試合内で別途確認する。

行動の保守的合計最大0.892195954秒、最大RSS 0.898059845 GiB。
記録された試合外側時間は最大684.594813秒。行動3秒/RSS7.5GiB/外側1800秒を維持。
旧再利用TF1Sの個別外側時間は未記録で、推測値を追加しない。旧Notebook全体1166.555秒と両対戦完走は確認済み。
固定L50 SHA 0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d。
ZIP SHA a9044de9fb2d1d6feaaf4e656c9b4ace20089927f4f219def75d1ad0014f8d54。

[全原票検査](final_raw_verification.json) / [全API照合](final_live_api_verification.json) /
[終了時の固定snapshot](final_recovery_snapshot.json) / [再現用解析器](analysis/finalize_recovery.py)。
各jobのrecovery_report.jsonとrecovered/inventory.jsonに出所・原票SHAを保存。
原票gzip・重み・ZIP・重複helper/payloadはローカルに保持しGitへ追加しない。生のcontroller state/log/aggregateもGitへ追加しない。
ローカルASRC/Ray/torch起動なし。今回の測定を最終提出条件全体の検査完了とは扱わない。

## 終了状態と次の作業

再開監視は07:00:23 JSTから18:15:06 JSTまで、11時間14分42.6秒（40482.622838秒）で終了。
監視PID34307/caffeinate34308は終了済み、idle sleep抑制解除。全184回収済みなので--watch再起動や追加POSTは不要。
次はTF2の改善/悪化条件を原票で事後診断し、別仮説を固定する。今回の結果だけでは独立追試を自動開始しない。
既存の提出前確認・既知依存整合性・公式未提出・GPU NaN等の残課題は従来記録を維持する。
