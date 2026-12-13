# SPR の試験：途中の出来事

## 12/13 19:18 JST 先頭job serial 1 が Kaggle に拒否され、12/13 22:20〜12/14 00:05 JST 両 controller が止まった

- exploration_0 serial 1（`defence-ai-spx1`）のPOSTは「Maximum batch CPU session count of 5 reached.」で拒否（kernelId 0）。kernel は作られず、controller は受理不明として見張り続けた（follow は HTTP 404）。
- 拒否の跡で一覧の匿名行（一度も実行されていない印）が4つ→5つに増え、12/13 22:20 JST に LCD追試の10 job目の回収が終わった後、LCD追試・SPR とも5枠すべて実行中と数えて新しいPOSTが止まった（300秒の同条件再POSTも「枠が満杯」で止まった）。
- 12/14 00時台 ユーザー確認「実行中0件（5つとも空き）」→ `experiments/2026-11-02_pmix-live-backend/anonymous_idle_addendum_20261214.json`（匿名行ちょうど5つ・どれも一度も実行されていない印なら空き。6つ以上は実行中）と `restart_policy.py` の ADDENDUM3・テストを足し、両 controller を入れ直した（`live/state_before_restart_20261214.json`）。
- 入れ直した controller が凍結の300秒規則どおり serial 2（`defence-ai-spx2`、再試行 1/2）をPOSTし受理（12/14 00:05 JST）。serial 1 は `recovery_done.json` に `never_created_rejected_by_platform`（rc探索 12/06・E2C 12/11 と同じ扱い）。記録は `live/note_20261214_rejected_first_post/README.json`。
- コード・seed・判定・条件は不変。結果は読んでいない。
