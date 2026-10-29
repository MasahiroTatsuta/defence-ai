# O1_raw教師契約・CPU評価検査の改修と境界テスト

新しい実装を別moduleとして追加し、旧O1の[-1,1]契約、旧CPU実装/manifest/原票、学習重みとZIPは変更していない。GPU8h上限とSTOPは維持し、13h案は未承認のまま。新しいGPU/CPU対戦や外部POSTは0。

## 実装

- `src/terminal_teacher_raw.py`: Ctrainは元episodeをそのまま返し、O1_rawだけoutcomeを公式生U=2S−1へ置換する。旧O1という群名を新APIへ渡す操作は拒否する。moment/reward/score/MatchMaker値の参照を維持し、追加forward/乱数操作なし。新schema `o1-raw-terminal-teacher-v1` で旧受理票と区別する。
- 全Fighter inventory/配賦/公式得点再計算は既存validate_probeで照合し、bool-as-int、非有限な旧score/公式S/U、float32変換overflowを追加拒否。目標は無変換で保存し、float32の実表現だけ別witnessへ記録する。Ctrainの二値outcomeは維持する。公式raw値が有限でも、O1のfloat32目標へ変換できなければ拒否する。
- `src/official_raw_result.py`: 原票の両陣営Hit/Shot・率・時間点・勝敗・終了理由を再計算し、負のSや1超のSも公式式一致なら受け取る。NaN/Inf、bool、改ざん、欠損、エラー試合を得点へ変換しない。
- `kaggle_nb/o1_raw_cpu_check.py` / `o1_raw_cold_gate.py`: 新契約の得点に加え、4 CPU・公式応答3秒未満・factory+初回応答3秒未満・RSS7.5GiB未満・warmupなし・1thread・カード/seedの一致を検査。原票SHAを出力する。`score_row`は得点と資源だけの検査なので **verified=False** とし、全stream・NN・初期物理/RNG・3者比較の独立監査前は性能標本へ受理しない。
- `kaggle_nb/o1_raw_evaluate.py`: route/armをO1_rawとして区別し、raw得点契約・原票SHA・固定seed数/両色/全相手/完全3者組を要求。verified/error/欠損/重複拒否を保持。範囲によるクリップや除外は行わず、O1_raw対CtrainとR0の両方、seed平均差2SE、片側p<=.025、guard、探索/独立追試の4票を要求する。SE=0のprimaryを合格へ変えない。新しいp値や採用境界の緩和はない。

公式カウンタの整合性検査は実装したが、独立イベントstreamの存在をこの単独CPU結果検査だけで証明したとは扱わない。完全なKaggle実行/回収器へ接続する際に原票SHAと全stream監査を束縛する。

## 検証

新11テスト＋旧22回帰＝33テスト合格。既存の配布得点AST3,564条件の照合も継承して再実行した。新テストは通常、loserだけ多重Hit、勝者S>1/U>1、負S/U<-1、PENALTY、TIMEUP、ゼロ発射、bool/負計数/非有限/改ざん/欠損、float32 overflow、cold/timeout/RSS/CPU条件、欠損・重複・異契約・未検証行、2対照・guard・SE=0・4票欠損の拒否を含む。

新旧教師接続を実保存済み115 probeへ再適用し、普通の範囲でoutcome一致、Ctrainの同一episodeを確認した。既存native CPU原票の5相手×赤青=10条件へ新CPU検査を適用して全合格。再演は保存JSONを読む標準ライブラリのみで、新しい性能試合へ加算していない。

ローカルでtorch/numpy/Ray/ASRCをimport・起動していない。Python3.10構文検査合格。既存ユーザー変更のapi_rate.jsonはそのまま保持した。

## 未確認・次段階

float32目標が有限でも二乗損失や勾配がoverflowし得る。人工値1e20のfloat32目標は有限、二乗誤差のfloat32化はoverflowすることも境界検査し、receiptの `native_numeric_update_verified=False` を維持する。**実Torchでの損失・勾配・clip・Adam・315tensor strict CPU再ロードを合格とはしていない。**

次は新契約を新SourceのGenerator/replay/固定batch/CPU全stream監査/回収器へ明示接続し、旧O1票が受理されないことを確認する。範囲外の実/人工batch・終局/paddingの検査要求をnative_batch_requirements.jsonへ保存した。使用済みseedを新規学習や性能seedへ再利用せず、Input/台帳・全工程予算を確認し、GPU予算の承認後だけnative疎通へ進む。現在のコードは既存ランチャーを新契約へ向けておらず、launch_ready=False。
