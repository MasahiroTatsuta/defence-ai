# 時間診断保存版1の回収結果（2026-10-03）

**計測ありの1試合は完走。時間値の照合不備によりNotebookが停止し、計測なしの2試合目は未実行。** defence-ai16保存版1/kernel136793470のAPIはerror。ノート全体を成功扱いせず、対戦完走と照合失敗を区別する。

96出力＋API4原本、30,171,962 bytesを `recovered/` に回収。API実保存4セル/保存版/CPU/Private/Internet Off/Input defence-ai4保存版2＋defence-ai11保存版1を照合。固定計画/helper33件/配布・Agent/全3入力重み/ZIP/環境を再検査した。SHA一覧は [recovery_inventory.json](recovery_inventory.json)、検査と数値は [recovery_verification.json](recovery_verification.json)、再検査コードは [inspect_recovery.py](inspect_recovery.py)。新規POST・再実行・候補変更なし。

## 停止理由と再検査

元の `prefix_check` はfallback原票の `adapter_seconds` だけを照合から除外し、同じく実時間の `measurement_seconds` を残していた。こちらの検査器の不備で、1試合目完走後のchecking_diagnostic段階に停止した。元の代用検査はadapter時間の変更だけを試しており、この漏れを検出できなかった。

保存版1のコード・固定計画・原票・失敗判定を変更せず、元の照合失敗をローカルでも再現した。その上で別の回収解析としてfallback最上位の時間値2項目だけを除外し、旧中断原票と新完走原票を再比較した。全2036判断で時間値が異なる一方、判断内容は完全一致した。

| 旧中断原票 | 比較した完全なJSON行 | 結果 |
|---|---:|---|
| trace | 1526 | 全項目一致 |
| decisions | 1525 | 全項目一致 |
| fallback | 2036 | adapter_seconds/measurement_seconds以外は全項目一致 |
| weapon_pipeline | 1526 | 全項目一致 |

初期RNGのSHAも一致。旧中断原票の元SHA・保存版1へ固定した旧prefix SHAを先に照合している。時刻/NN行動/標的判断/RNGの改ざんは拒否し、他の3ストリームには時間除外を適用しない。元gzipの欠損フッターを修復した原票へ置換せず、旧失敗試合を性能標本に昇格しない。完了専用 `verify_results.py` はfailedを拒否し、成功専用報告 `complete_recovery_report.json` は未作成。

## 完走した1試合

seed26100211/Red/BenchMark/通常A、固定L50。simulation 1800秒/1800stepまで完走、結果Draw。全原票manifest・実勝敗/score・観測/NN/ゲート/弾/キュー・候補計算込み行動3秒とRSSを再検査成功。対戦エラー0、標的変更0、行動最大0.372260秒、最大RSS0.882172 GiB。強さの証拠としては加算しない。

Notebook全体は764.537秒（12分44.5秒、環境復元・確認を含む）。計測器全体は547.129秒（9分7.1秒）、対戦本体ログは538.445秒。計測器全体のprocess CPUは545.998秒。この差だけで過去の別実行の速度や負荷原因を断定しない。

| 処理（入れ子のexclusive時間） | 秒 | 計測器全体に占める割合 |
|---|---:|---:|
| trace snapshot/write等 | 221.936 | 40.56% |
| env.step（内側adapter分を除く） | 193.851 | 35.43% |
| Policy（両陣営、初回ロード込み） | 62.364 | 11.40% |
| adapter/flush/pipeline等 | 55.145 | 10.08% |
| 初期化 | 0.006 | 0.00% |
| その他・未割当 | 13.827 | 2.53% |

inclusiveを加算していない。env.stepは物理計算だけでなく観測等も含む。trace以外にも原票記録の処理があり、この表を全記録の純粋な負荷とは扱わない。記録を省略した対照試験ではないため、記録なしの速度向上を推定しない。

今回は旧1525秒の中断地点を越えて正常終了し、再現された停止/無限ループはなかった。旧600秒超過は失敗原票で確定しているが、今回は同じ条件でも完走時間が600秒未満。旧実行時の区間計測がなく、ホスト性能差等を原因と確定できない。

## 次の作業と未完了

照合の時間除外を2項目へ修正した別の固定計画で、未実行のbaseline_full 1試合を準備する。今回の計測あり完走原票をSHA・出所を再検査して取り込み、元fallback_validate.pyのbaselineとの全再現・時間差を確認する。計測あり1試合の単純再実行は不要。新しいNotebook・API開始は今回行っていない。

診断2試合の全再現は未確認で、残り148カードの再開条件は未達。性能は元12完走/残り148のnot_evaluable、診断の性能標本0、固定L50/提出ZIP/正式no_candidate_selectedを維持する。全試合上限・分割・取り込み検査器・再開Notebookは未固定/未実装。詳細条件は [RESUMPTION_DESIGN.md](RESUMPTION_DESIGN.md)。行動3秒/RSS7.5GiBは継続する。
