# SPR の試験：途中の出来事

## 12/13 19:18 JST 先頭job serial 1 が Kaggle に拒否され、12/13 22:20〜12/14 00:05 JST 両 controller が止まった

- exploration_0 serial 1（`defence-ai-spx1`）のPOSTは「Maximum batch CPU session count of 5 reached.」で拒否（kernelId 0）。kernel は作られず、controller は受理不明として見張り続けた（follow は HTTP 404）。
- 拒否の跡で一覧の匿名行（一度も実行されていない印）が4つ→5つに増え、12/13 22:20 JST に LCD追試の10 job目の回収が終わった後、LCD追試・SPR とも5枠すべて実行中と数えて新しいPOSTが止まった（300秒の同条件再POSTも「枠が満杯」で止まった）。
- 12/14 00時台 ユーザー確認「実行中0件（5つとも空き）」→ `experiments/2026-11-02_pmix-live-backend/anonymous_idle_addendum_20261214.json`（匿名行ちょうど5つ・どれも一度も実行されていない印なら空き。6つ以上は実行中）と `restart_policy.py` の ADDENDUM3・テストを足し、両 controller を入れ直した（`live/state_before_restart_20261214.json`）。
- 入れ直した controller が凍結の300秒規則どおり serial 2（`defence-ai-spx2`、再試行 1/2）をPOSTし受理（12/14 00:05 JST）。serial 1 は `recovery_done.json` に `never_created_rejected_by_platform`（rc探索 12/06・E2C 12/11 と同じ扱い）。記録は `live/note_20261214_rejected_first_post/README.json`。
- コード・seed・判定・条件は不変。結果は読んでいない。

## 12/14 02:59 JST 先頭job（spx2）の Host 独立検査が目標点の完全一致だけで不合格 → 許容を直して同じ回収物で合格

- spx2 は Kaggle 上で44試合とも完走し（Kaggle 側の s1_check は合格）、全原票856ファイル 29.4MB を回収。Host の検査で SPR の22試合のうち2試合（HK2 Red t=627、BMR Blue t=357）の1行ずつが `spr_verify.row()` の目標点の完全一致で止まった。ずれは x か y の最下位1桁（約1.5e-11 m、Kaggle〈Linux〉と Host〈macOS〉の三角関数の丸め）。距離（相対1e-6）・方位（2e-12）・ほかの全項目は一致。
- 2試合とも、試合でも方策でもない計測器の照合値なので、11/17 S2探索の前例と同じく Host 側の照合だけを「座標ごとに相対1e-9」（実測のずれの約1万倍、1 mm のずれは拒否）に直し、回帰検査 `test_target_tolerance.py` を足した。Kaggle へ送る `spr_helpers.zip` は変えない（残りの job も凍結の bytes のまま）。
- 同じ回収物を検査し直して44試合とも `all_raw_independently_verified`（先頭jobの関門〈4因子・仕組みの確認 (a)〜(d)〉を満たす）。失敗した票は `runs/exploration_0_02/recovery_done_target_exact.json`、停止時の error/state は `live/halt_20261214T0300/`。`release.json` の amendments に前後の SHA を記録し、files_sha256 の `helpers/spr_verify.py` を新しい SHA にした。controller を入れ直して exploration_0 を受理（03:06 JST）。seed・カード・腕・判定は不変。

## 12/14 03:20〜15:30 JST exploration_1 serial 1（spx3）の拒否 → 匿名行6つで全 controller が停止

- 03:20:25 UTC+9 に LCD confirmation_18（ldy19）、8秒後に exploration_1（spx3）をPOST。最後の1枠を両方が空きと数え（ldy19 の post_once.lock は spx3 の手元の数えの後に書かれ、一覧にもまだ出ていなかった）、spx3 は「Maximum batch CPU session count of 5 reached.」で拒否（kernelId 0）。
- 拒否の跡で匿名行が6つになり、LCD の19 job 目の回収後は LCD・SPR・SPR実ZIP7 がすべて満杯と数えて停止（約半日、動いていた job 0）。
- 12/14 15時台 ユーザー回答「0件・今後も一般化」→ `experiments/2026-11-02_pmix-live-backend/anonymous_idle_general_20261214.json`（一度も実行されていない印の匿名行は数に関係なく空き。別の形が1つでもあれば従来どおり）と restart_policy・テストを足した。
- 同時POSTの競合を避けるため、SPR の試験の controller は止めたまま、LCD（confirmation_19 → ldy20 受理）と SPR実ZIP7（actual_ZIP_0 → spz1 受理）だけを先に入れ直した。再試行の残りは exploration_1 の出し直しで使い切るので、SPR実ZIP7 の2 job 目のPOSTの後に SPR を再開する（再開すると300秒規則で exploration_1 serial 2 を出す）。spx3 は serial 2 の受理後に never_created_rejected_by_platform として閉じる。
- 停止前の state は `live/state_before_restart_20261214T1530.json`。コード・seed・判定は不変。
- 15:32 JST SPR実ZIP7 の2 job 目（spz2）の受理を待って SPR の試験を再開。exploration_1 serial 2（spx4、再試行2/2）が受理し、spx3 を never_created_rejected_by_platform で閉じた。見張りも3つで立て直した。

## 12/15 03:15 〜 13:26 JST exploration_14（spx17）の回収の途切れ

- 03:09 に始まった原票の回収が 665/851 ファイルで途切れた（03:15）。04:17 の再開で、Kaggle の `lastRunTime` の食い違いにより `refuse overwrite of original API snapshot`（`recover.py` 48行）で止まり、controller は「未解決のエラー」で停止。見張りは自分で再開しない種類なので約9時間止まっていた（完了待ちの見張りの条件にこの停止が入っていなかった）。
- 13:18 に前例（E2L exploration_13）どおり `tools/refetch_interrupted.py` で同じ版の851ファイルを別の置き場へ取り直し、途中の665ファイルと bytes 全一致を確かめて `recovered/files` に入れた（途中分は `recovered_interrupted_20261215T041843Z/`、照合は `interrupted_recovery_compare_20261215T041843Z.json`、止まったときの記録は `recovery_error_lastRunTime_20261215T041843Z.json`）。controller は止まっていたので、道具の一時停止の相手はダミーのプロセスにした。
- controller を入れ直し、controller 自身の回収が記録・inventory・Host 独立検査を行って合格、13:26 に完了。
