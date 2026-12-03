# V1：1秒ごとに行動する相手での測り直し（実行dir）

設計・判定式：[design.md](../2026-12-03_v1-design/design.md)・[judge.py](../2026-12-03_v1-design/judge.py)（SHA ad4f287c…68da、初回POST前に固定）。

- 腕（こちら側）：R0・S1a・Q1・E1・S3（公開に出した提出ZIPそのもの）、L1（未投稿、探索で使った候補ZIP）。Kaggle側でR0の13ファイル＋各腕の追加・変更ファイルから組み、全memberのSHAを照合し、公開に出した5腕は提出ZIPのSHAまで作り直して確かめる（`build.py`、`arm_bindings.json`）。
- 相手（1秒ごと）：BMF（配布BenchMarkのまま）、BMR（`args.json` を Random）、BMA（Fixedの `dPrioritizedAdvance` を2.0）。設定ファイルのbytesは `v1_opponents.json` で固定。Hostは、試合の記録に残った相手Agentの設定がカードの相手と一致することを全試合で照合する（`verify.py`）。
- 1 job＝1 seed×6腕×3相手×2色＝36戦、12 job（432戦）。seedは `v1_seed_binding.json`（監査・予約済み、28231001〜012）。
- 先頭job `screen_0` の全回収・Host独立検査に合格してから、残り11jobを最大5並列（`python3 -B control.py`）。再試行は2jobまで。期限 12/05 23:59 JST（`clock.json`）。
- 記録・検査はS3探索と同じ（s1_worker・d1_replay・check_result、全API原票、公式制限、NN行動の厳密再生、合法入力のtrace）。規則の全行再計算（s1_check）は行わない（凍結済みの腕。V1は採否ではなく較正と選び直しの診断）。
- 完了は `all_cases_completion.json` → `python3 -B analyze.py`（`judge.py` を呼び、`analysis.json`・`records.json`）。止まっていたら `python3 -B control.py`（POST済みのjobは再POSTしない）。回収の停止は `tools/recovery_stall_watch.py` でも見張る。

手元の検査：`test_projection.py`（Notebookの展開・腕の組立てと提出ZIPの再現・相手3種の用意・judgeの固定）→ `local_checks.json`。
