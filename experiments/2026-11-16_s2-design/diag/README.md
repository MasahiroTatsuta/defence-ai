# S2設計の診断スクリプト

どれも読取り専用・stdlibのみ。結果の写しは `output.txt`（設計1章の数値の出どころ）。

| スクリプト | 入力 | 出力 |
|---|---|---|
| `extract_matches.py <out.json>` | S1探索240＋S1a追試360の `s1_legal.jsonl.xz` と `validation_results.json` | 試合ごとの要約（終局、到達時刻、発射、突破役の経過）。約1分 |
| `extract_launches.py <out.json>` | 同上 | 発射ごとの距離・高度・速度、高度帯ごとの水平速度、突破役の標的選択。約1分 |
| `extract_speed.py <out.json>` | 同上 | 同じ機体の高高度と低高度の速度 |
| `summary_endtimes.py` / `summary_striker.py` | カレントの `matches.json` | 終局時刻・到達時刻・突破役の高度と速度の集計 |
| `summary_launches.py` | カレントの `detail.json` | 発射距離と高度、当たり具合の目安、標的選択 |
| `sustained_speed.py` | S1の600戦 | 高度を保って水平に飛び続けた区間（結果は0区間） |
| `benchmark_tracks.py` | S1a実ZIP7の7戦 | 観測した相手戦闘機の高度と速度（BenchMarkは高度12,000m） |
| `public_steps.py` | 回収済みの公開パッチ全件 | 終局までのstep数の分布、TIMEUPのstep数 |
| `public_s1a_steps.py` | 11/16回収の公開パッチ | S1a・R0の勝敗ごとのstep数 |

再実行の例：`python3 -I extract_matches.py matches.json && python3 -I extract_launches.py detail.json && python3 -I summary_endtimes.py`（中間のJSONはGitに入れていない。作業用の場所で実行する）。
