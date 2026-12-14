# LCD 実ZIP7 の途中の出来事

## 12/14 18:37 〜 12/15 04:20 JST actual_ZIP_1 serial 1（ldz2）の拒否と、完了の書き込みの遅れ

- 18:37 に actual_ZIP_1 の最初の投稿 `defence-ai-ldz2` が Kaggle に「Maximum batch CPU session count of 5 reached.」（kernelId 0、versionNumber 0）で拒否された。SPR の試験と同時に最後の枠を取り合った競合（12/14 03:20 の spx3 と同じ形）。
- 300秒の規則（`wants_retry`）で 18:58 に同じ条件の `defence-ai-ldz3` を出し直し（再試行 1/1 を使用）、受理。19:32 に全回収・Host 独立検査に合格（135原票）。
- controller は拒否された ldz2 を「受理されたか不明」として見張り続け、`all_cases_completion.json` を書かなかった（SPR の spx1 と同じ）。
- 12/15 04:20：前例どおり `runs/actual_ZIP_1_01/recovery_done.json` に `never_created_rejected_by_platform` を書き、ldz2 の見張りを止め、controller を入れ直した（直前の state は `state_before_restart_20261215.json`）。controller はそのまま完了を書いた。seed・合否・コードは不変。
