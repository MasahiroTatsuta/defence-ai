# V3：G2H は BMR に崩れるか、T1（突破役の降下）で直るか（実行dir）

設計・判定式：[design.md](../2026-12-05_v3-design/design.md)・[judge.py](../2026-12-05_v3-design/judge.py)（SHA 9c5bd5a2…f092、初回POST前に固定、検査32項目）。

## 中身

- **腕（4つ）**
  - L2・G2H：提出ZIPそのもの（実ZIP7合格）。
  - T1：[T1 source](../2026-12-05_t1-source/README.md) の候補ZIP（G2H＋T1）。
  - L1H：[G2 source](../2026-12-03_g2-source/README.md) の候補ZIP。
  - 腕はKaggle側で、R0の13ファイル＋各腕の追加・変更ファイルから組み、全memberのSHAを照合します（`build.py`、`arm_bindings.json`）。
  - L2とG2Hは、提出ZIPのSHAまで作り直して確かめます。
- **相手：** BMRだけです（配布BenchMarkの `args.json` を Random。V1と同じbytes、`v3_opponents.json`）。Hostは、試合の記録に残った相手Agentの設定がBMRと一致することを全試合で照合します（`verify.py`）。
- **戦数：** 1 job＝2 unit×4腕×2色＝16戦で、8 job（128戦）です。
  - seedは `v3_seed_binding.json`（監査・予約済み、28261001〜016）。unit u は seed s_u で、4腕・2色に共通です。
- **進め方：** 先頭job `screen_0` の全回収・Host独立検査に合格してから、残り7jobを最大5並列で進めます（`python3 -B control.py`）。
  - 再試行は2jobまでです。期限は 12/07 23:59 JST（`clock.json`）です。

## 記録と検査

- **計測：** V1と同じです（s1_worker・d1_replay・check_result、全API原票、公式制限、NN行動の厳密再生、合法入力のtrace）。
- **規則の全行再計算：** Kaggle側で `s1_check` を走らせ、Hostで再計算して一致を確かめます。
  - L2は `l2_verify`（切り替え630秒）。
  - G2H・L1Hは `g2_verify`。
  - T1は `t1_verify`（T1の記録を照合して、T1の前へ戻した行を `g2_verify` のG2Hへ渡す）。
  - どの規則も全行で評価され、例外が0であること（`verify.rule_checks`）。
- **先頭jobの関門：** T1の腕の4試合で、T1が当たった行の平均が10行以上であること（見込みは対BMRで58.9行/試合）。

## 手元の検査

- `test_check.py` → `check_test.json`：V3の `s1_check` を検査します。
  - L2・G2Hの実記録で、Kaggle側の結果と全項目一致すること。
  - T1・L1Hは、実記録へ規則を当てはめた合成dirで通ること。
  - 腕の取り違え6種を拒否すること。
  - 4腕の `rule_checks` が通ること。
- `test_projection.py` → `local_checks.json`：次を確かめます。
  - Notebookの展開。
  - 腕の組立てと提出ZIPの再現。
  - 腕の定数がprobeの期待値と一致すること。
  - 相手BMR。
  - judgeの固定と自己検査。
  - 検査器のbytes。

## 完了と再開

- **完了：** `all_cases_completion.json` → `python3 -B analyze.py`（`judge.py` を呼び、`analysis.json`・`records.json` を書きます）。
  - 経路は design.md 3章・5章のとおりです。
- **止まっていたら：** `python3 -B control.py` で再開します（POST済みのjobは再POSTしません）。
- **回収の停止：** `tools/recovery_stall_watch.py` でも見張ります。
- `terminal_cache.json`：G2H実ZIP7の記録を写したものです（終了済みkernelの照会を省く。終端でない行は毎回確かめ直す）。
