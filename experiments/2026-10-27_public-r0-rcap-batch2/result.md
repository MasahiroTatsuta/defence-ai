# ready・Rcapの新しい公開パッチ結果（10/27 17時台）

2026-10-27 17:18〜17:19 JST更新のDownloads新原票2件、5,427bytesを無変更保存。
前回11時台の保存原票を上書きせず、今回のDownloads一致/全SHA/CSV20行/
Decimal対独立float集計と、前回保存SHAの不変を確認して合格した。

| ファイル名による区分 | レーティング | 前回原票との差 | 先頭record | 掲載明細10件 | 自軍平均 ± 記述SE |
|---|---:|---:|---|---|---:|
| learnerr0_e30_20261024_ready.zip | 1614.779110 | −12.230311 | 8勝5敗（13件） | 5勝5敗 | 0.474161 ± 0.105912 |
| learnerr0_rcap1p0_e30_20261023_experimental.zip | 1569.992107 | ＋30.497131 | 5勝7敗1分（13件） | 3勝7敗 | 0.364711 ± 0.096069 |

ready−Rcapのレーティング差は44.787003。前回の87.514446から差は縮まったが、今回もreadyが上。
先頭recordの数値差はreadyが＋3勝/＋2敗、Rcapが＋2勝/＋3敗。掲載明細とは合算しない。

全20明細でerror=false、logsは空、全ELIMINATION。readyは赤2勝3敗・青3勝2敗、
Rcapは赤2勝3敗・青1勝4敗。
前回明細との内容一致は、全項目でもfinishedTimeを除いても両方0件。
ただし試合IDがないため新規独立試合数を確定する根拠にはしない。

原票には提出ID・サーバーZIP SHA・相手・seed・バッチ日時がなく、対応はファイル名による。
公開点の増減と固定CPU比較の効果推定を区別し、Rcap/D1のローカル不採用・R0維持の判断は変更しない。
今回の新規対戦・学習・投稿・ZIP変更・固定比較への標本加算は0。
前回ユーザー報告のD1/10/27 readyの新しい原票は今回のDownloadsにはない。

[集計](summary.json) / [全掲載明細](matches.csv) / [前回との差分](comparison.json) /
[独立検査](verification.json) / [ready原票](recovered/learnerr0_e30_20261024_ready.txt) /
[Rcap原票](recovered/learnerr0_rcap1p0_e30_20261023_experimental.txt)
