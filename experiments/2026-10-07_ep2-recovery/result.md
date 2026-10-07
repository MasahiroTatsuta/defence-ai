# 6戦の出力を回収、195は検査器のPython算術差で停止

2026-10-07 22:58:40 JSTのGET照合で、defence-ai193/194 v1はcomplete、195 v1はerror。全414原本（396成果物＋API18）/115,282,249 bytesのSHA・実版・保存4セル・固定image・CPU/Private/offline/TPU Off・Input4 v2/11/173/174 v1・出力一覧/最終ログを照合した。元archiveは全SHA不変。KaggleのlastRunTimeだけが回収時と変わっていたため、最新metadataを別snapshotへ保存し、元metadataは保持した。

| Notebook（すべてv1） | Kaggle状態 | 対戦原票 | 正式な診断受入 | 指定Python3.10による今回の独立原票検査 |
|---|---|---:|---:|---|
| 193 / kernel137472608 | complete | 2完走・対戦エラー0 | 2 | 全962 NN/物理/ゲート/元A/同CPU一致 |
| 194 / kernel137474116 | complete | 2完走・対戦エラー0 | 2 | 全2,456 NN/物理/ゲート/元A/同CPU一致 |
| 195 / kernel137474149 | error | 2完走・対戦エラー0 | 0 | 全1,504 NN/物理/ゲート/元A/同CPU一致、元errorを合格へ上書きしない |

計6試合/4,922 NNを独立再検査した。冷起動込みの行動時間に同stepのadapter計算を加えた保守的最大は0.533751693秒、RSS最大954,265,600 bytes（0.888729 GiB）、CPU affinityは全試合[0,1,2,3]。全NN観測/実引数/logits/hidden/マスク・RNG/bytesと、元30 helper・共通NN helper・Agent/L50/ZIP・環境・制限を照合。193/194の2報告はverify_jobを原票から再実行し保存報告と一致。195も指定Python3.10では全matchチェックと元A全ストリーム/同CPU NN752件/411秒固定点の一致が通るが、元Notebookのerror・summary/checking_match/error_matches=1・failure_report/POST lockを残した。[全原票検査](raw_verification.json)、[6試合一覧](matches.csv)。

全3対は読取り診断で、適用target変更0。193/194の提案変更0、195の提案変更3。通常AとEP2_readonlyの全物理/観測/行動/射撃過程/RNG/結果は一致し、NN側録も各対byte-exact。固定確認点は193のsingle_closing_original/target0/元ゲート失敗、194のno_closing、195のchanged_Blue_BenchMarkの計5分類。実動作診断と性能比較は未実行で、改善の根拠にはしない。

195の停止箇所はrun_batchのcheck_match→independent_decision→`result == choose(...)`。対戦/NNを動かすPython3.10.12ではsumが逐次加算、Notebook側のPython3.12系では浮動小数点のsumが補償加算になる。Notebookの3.12系はtracebackの実packageパス、対戦の3.10.12はmatch.logのPython表示で確認。正確なNotebookのpatch版は直接記録されていないが、ローカルPython3.12.9で同じ停止を再現した。Python3.12からsumの浮動小数点算法が変わったことは[Python公式文書](https://docs.python.org/3.12/library/functions.html#sum)と[CPython v3.12.0の実装](https://github.com/python/cpython/blob/v3.12.0/Python/bltinmodule.c#L2444)で照合した。

全3 EP2_readonly側録の2,461判断を、実Agent/NNを呼ばず保存幾何値だけで別Pythonにて再計算した。指定3.10は全件完全一致・不一致0、3.12は195の2レコードでrange_rate_mpsのみが不一致。接近判定・候補・距離・RNorm・順位・chosen_target・変更判定など、それ以外の全値は一致。初回630秒Blue/BlueF1の候補index1の積は[29303518.0129995, −5474399.05108139, 112111.14957623754]。逐次和23941230.11149435と3.12の和23941230.111494347により、側録360.7707788222319 m/sと再計算360.7707788222318 m/sで末尾1bit差（5.684341886080802e−14）。どちらも非接近、選択target4も同じ。独立検査器は逐次加算、chooseはそのPythonのbuiltin sumを使うため、3.12側で内部一致assertが落ちる。NN不一致・ミサイル発射失敗・マウント失敗とは異なる。今回は許容差を加えず、指定3.10の計算との一致を事後診断しただけ。[3.10再計算](numeric_python310.json) / [3.12の停止再現と差](numeric_python312.json)。

私が追加した独立検査器をNotebook側のPythonから呼ぶことで、この版による算術差を見落としていた。原因を原票と同版系再現で特定したが、修正・再開は今回行っていない。元EP2規則/probe SHA・Agent/L50/ZIP・凍結Notebook/検査器を変更せず、正式受入を失敗195込みへ書き換えない。

監視は2026-10-07 20:12:18 JSTに開始後31分23.1秒で新規停止。失敗検出時に194も回収できており、GET時点でcontroller91176/caffeinate91177は終了、実行中/回収待ち0。正式診断4/24、性能0/160/not_evaluable/no_candidate_selected。196〜224全29slugは完全所有一覧に存在せず未開始。実行されなかった試合は18診断＋160比較＝178。195の2診断は別記の失敗Notebook、再開前に検査器修正と受入方針を固定する。現時点で224まで自動継続する状態ではなく、追加Save/同版POSTをしない。Macの常時稼働は不要。

今回POST/対戦/forward/学習/性能追加0。414原本と全559消費源のSHA、CSV、全原票再検査、数値比較、版/停止/件数を[検証記録](verification.json)に封印する。CPU/最終提出条件全完了とは扱わない。次は[指定Python3.10への検査統一と段階再開](next_steps.md)。
