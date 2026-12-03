# V2：速攻型の相手（S3を相手に使う）での較正と守りの選び直し（実行dir）

設計・判定式：[design.md](../2026-12-03_v2-design/design.md)・[judge.py](../2026-12-03_v2-design/judge.py)（初回POST前に固定、SHAは `release.json`）。

- 腕（こちら側、7つ）：R0・S1a・Q1・E1・S3（公開に出した提出ZIPそのもの）、L1（未投稿、探索で使った候補ZIP）、S3G（S3の `s1_arm.py` の `GUARD_AFTER_S` だけを630.0→0.0にしたもの＝S3＋開始から守り役1機）。Kaggle側でR0の13ファイル＋各腕の追加・変更ファイルから組み、全memberのSHAを照合し、公開に出した5腕は提出ZIPのSHAまで作り直して確かめる（`build.py`、`arm_bindings.json`）。
- 相手（速攻型、R0と同じ型）：HS3（S3の提出ZIPのmemberそのもの、ZIPのSHAまで作り直して照合）、HK2（HS3の `s1_arm.py` の `STRIKERS` だけを1→2）。試合ごとに組んだ相手のmemberのSHAを `opponent_binding.json` に残し、Hostが固定値と照合する（`verify.py`）。
- 1 job＝1 seed×7腕×2相手×2色＝28戦、12 job（336戦）。seedは `v2_seed_binding.json`（監査・予約済み、28232001〜012）。
- 先頭job `screen_0` の全回収・Host独立検査に合格してから、残り11jobを最大5並列（`python3 -B control.py`）。再試行は2jobまで。期限 12/06 23:59 JST（`clock.json`）。V1の全job起動の後に起動する（Kaggleの同時5枠を超えない）。
- 記録・検査はV1と同じ（s1_worker・d1_replay・check_result、全API原票、公式制限、NN行動の厳密再生〈こちらと相手の2つのNN〉、合法入力のtrace、こちらの腕の定数）。規則の全行再計算（s1_check）は行わない（較正と選び直しの診断）。
- 完了は `all_cases_completion.json` → `python3 -B analyze.py`（`judge.py` を呼び、`analysis.json`・`records.json`）。止まっていたら `python3 -B control.py`（POST済みのjobは再POSTしない）。回収の停止は `tools/recovery_stall_watch.py` でも見張る。

手元の検査：`test_projection.py`（Notebookの展開・腕と相手の組立て・提出ZIPの再現・S3G/HK2の1行の違い・judgeの固定）→ `local_checks.json`。
