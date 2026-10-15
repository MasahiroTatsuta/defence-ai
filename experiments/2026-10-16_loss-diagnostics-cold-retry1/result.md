# 251回収：通常側完了、記録側の時刻取得で停止

2026-10-16 01:07 JST頃、defence-ai251 v1/kernel138878748を全回収。
64出力＋API5原本＝69ファイル、4,964,190 bytes。全SHA・保存4セル・固定image・CPU・Private・offline・Inputを独立照合した。

250のSubmissionAgent配置漏れは解消し、環境検査・通常側cold prefixは完了。
通常側の保守的行動最大1.269342160秒、RSS917,409,792 bytes。
記録側はreset中のl50_viewでgetEpoch().toTT()を引数なしで呼び、TypeErrorを発生させた。
getEpoch()はTimeでなくEpochであり、TT換算原点は公開origin.valueから取得する必要がある。
記録側は行動開始前に停止したため、中立性合格0対・完走0・性能追加0。
Agent本体/重み/提出ZIPの不具合ではなく実験用診断処理の不備。

元251のcampaign/Notebook/原本/lockを保持。監視1395/caffeinate1396は終了、後続未開始。
次は別retry2へ時刻取得修正を保存し、配布C++宣言と実l50_viewのEpochスタブによる回帰検査を追加して同じ2カードを再確認する。

[独立検査](independent_audit.json) / [失敗ログ](../2026-10-16_loss-diagnostics-retry1/job01/recovered/files/lossdiag_retry1_p1_j01_20261015T160108Z_7d1f7a/matches/cold_prefix_L50_BenchMark_Red_recorded/match.log)
