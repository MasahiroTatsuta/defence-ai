# 最新candidate/ready公開結果の回収

2026-10-23 19:38–19:39 JST更新のDownloads原票2件、5,408bytesを無変更保存。全SHA、Downloads一致、前回保存SHA、Decimal/独立float集計、CSV全20行を照合して合格した。

|ファイル名による区分|レーティング|先頭record|掲載明細10件|自軍平均 ± 記述SE|
|---|---:|---|---|---:|
|20261022 candidate|1508.074676|3勝13敗2分（18件）|1勝9敗|0.138104 ± 0.073103|
|20261023 ready|1538.768088|2勝5敗1分（8件）|4勝6敗|0.427614 ± 0.100396|

両方とも明細error=false、logsは空、全ELIMINATION。candidateは赤1勝4敗・青5敗、readyは赤3勝2敗・青1勝4敗。先頭recordと明細の母集団は不明なので合算しない。readyの6敗は全件自軍3～4機残存、candidateは9敗中6件が自軍3～4機残存だが、公開の真値イベントや実環境がなく原因は確定できない。

手元のcandidate/ready ZIPはSHA `62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13` の**同一bytes**。公開ready−candidateの+30.693412をコード改善の効果とは扱わない。原票には提出ID/ZIP SHA/相手/seed/バッチ日時がなく、サーバーの同一提出物・公平比較・新規独立試合数は未確認。前回candidate名原票1527.456435との差−19.381759も参照値のみ。

新2原票間、candidate対前回明細とも、処理時間を除く内容一致は0件だった。試合IDがないため独立数の証明にはならない。既存840戦・8詳細診断・実ZIP7戦へ加算0。今回の新規対戦/学習/投稿/Agent・重み・ZIP・採否変更は0。

[集計](summary.json) / [全明細](matches.csv) / [参照比較](comparison.json) / [独立検査](verification.json)
