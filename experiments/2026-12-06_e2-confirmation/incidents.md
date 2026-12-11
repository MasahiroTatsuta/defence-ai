# E2C 途中の出来事（README.md は凍結対象なので、ここに書く）

- 12/08 21:58〜22:36 JST：confirmation_10（defence-ai-e2c11）の回収が途中（252/807ファイル）で途切れ、その後は Kaggle の `lastRunTime`（照会のたびに変わる）が保存済みの metadata と食い違って `refuse overwrite of original API snapshot` がくり返された（E2L・RC の exploration_13 と同じ型）。
  - 同じ版の807ファイルを別の置き場へ取り直した（GETのみ、1回の一覧で失敗0、`runs/confirmation_10_01/job01/refetch_log_20261208T133015Z.json`）。途中の252ファイルと bytes が全て一致することを確かめた。
  - controller（POSTの途中かもしれないので止めずに、1秒未満だけ一時停止）の間に、途中の原票を消さずに `recovered_interrupted_20261208T1335Z/` へ移し、取り直した分を `recovered/files` に入れた。記録（metadata 等）・inventory・Host独立検査は controller 自身の回収が行い、合格した（`all_raw_independently_verified`、44戦）。
  - 退避分との照合 `interrupted_recovery_compare_20261208T1335Z.json`：metadata の違いは `lastRunTime` だけ、ファイルの食い違い0。
- 12/08 22:37〜12/09 01:17 JST：上の記録を凍結対象の README.md に書き足したため、起動前の検査（release.json のSHA照合、launch.post 60行）で新しい起動が止まり、実行中のjobの回収後に controller が停止した（POSTの前、投稿0）。README.md を凍結時の bytes に戻し（SHA一致を確認）、記録はこのファイルへ移した。止まった印は `live/incident_20261208T1617Z_release_readme_edit/` へ移し、同じコマンドで再開した。条件・seed・コードは不変。

## 2026-12-11 16:40 JST：断られた投稿（confirmation_18 serial 1）を閉じ、最後の confirmation_19 を投稿できるようにした
- confirmation_18 serial 1（defence-ai-e2c19、12/09 08:08 JST）は Kaggle に「同時5枠が埋まっている」と断られ、kernel は作られていなかった（kernelId 0）。状態が終わりにならないので、controller は 12/09 から回収を待ち続けていた。12/09 12:57 の空き容量の確認（POST前）の post_error で新しい投稿も止めていたため、confirmation_19 は投稿されないままだった。
- 12/06 の RC 探索と同じ手順：serial 1 を `never_created_rejected_by_platform` として記録し（serial 2＝defence-ai-e2c20 は全回収・検査に合格済み）、古い post_error を `live/note_20261211_rejected_post_18_01/` へ移して controller を入れ直した。コード・seed・カード・判定は変えていない。
