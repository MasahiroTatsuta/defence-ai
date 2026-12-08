# LC 探索（L2＋E2・EVF・PD・RC の4因子をまとめた案、判定J3）の実行dir

設計・判定式：[run.md](../2026-12-06_lc-design/run.md)・[judge.py](../2026-12-06_lc-design/judge.py)（SHA `ad7e490f…0e9a`、`release.json` で初回POST前に固定）。選び方：[selection.json](../2026-12-06_lc-design/selection.json)（4因子すべて）。実装：[lc-source](../2026-12-06_lc-source/)。
RC探索（[rc-exploration](../2026-12-06_rc-exploration/README.md)）と同じNotebook・計測・controller・Host検査で、腕を L2・LC に替え、EVF探索の control の記録（`evf_control.jsonl.xz`）と検査（`evf_verify`）を足したもの。起動の手順は RC追試（[rc-confirmation](../2026-12-08_rc-confirmation/README.md)）と同じ（slot_gate・入力の確認のやり直し）。

## 何を比べるか

- **腕**：土台 L2（提出ZIP `learnerr0_l2_v120_20261128_experimental.zip`、SHA 42157d50…、公開の①。Kaggle側で提出の手順でZIPを作り直し、SHAの一致を確かめる）、候補 LC（`experiments/2026-12-06_lc-source/LC_candidate.zip`、SHA f3b6b17a…e970）。
- **LC の4因子**：E2（護衛の距離を30kmに保つ、E2L）、EVF（回避の向きを1秒ごとに決め直す、LF）、PD（撃った後に支援機が背を向ける、PD2の直しを含む）、RC（低い相手戦闘機へは RNorm .3 以下まで撃たない）。
- **相手**：速攻型 HS3・HK2、BMR、B26・A25、H（LC対L2）。1 unit＝22戦、job j は unit 2j・2j+1 の44戦。探索 30 unit（15job、660戦）。
- seed は `lc_seed_binding.json`（監査・予約：探索 28331001〜030、追試 28332001〜040、実ZIP7 28336001〜007）。

## 記録と検査

- **規則の全行再計算**（`helpers/s1_check.py`）：L2 → `l2_verify`〈切り替え630秒〉。LC → `lc_verify`（RC → PD → E2 → L2 の検査器の連鎖。各因子の記録を純粋な参照で再計算し、自分の変えた項目を戻して次へ渡す。RC は発射した行の標的の RNorm、PD は自機の弾を、同じ行の NN の入力〈`calls.jsonl.xz`〉と照合）と、control の行の `evf_verify`（LF と同じ、EV1 なし）。
- **先頭job `exploration_0` の関門**（native の代わり）：44戦すべてが検査に合格し、GブロックのLCの20試合で4因子それぞれの当たった行が平均 E2 20・EVF 1.0・PD 5・RC 10 行以上（judge の `MIN_ROWS_PER_MATCH` と同じ。見込み E2 85・EVF 5.9・PD 13.8・RC 22.8）。合格してから残り14jobを進める。再試行は2jobまで。
- 手元検査：`test_check.py`（EVF探索の L2・LF の実記録と、LF へ E2・PD・RC を当てはめた写しで verify_case が通り、改変・取り違え14種を拒む。規則の改変9種は Kaggle側の規則検査自身も拒む）、`test_projection.py`、`test_analyze.py`、`test_launch_retry.py`、`test_slot_gate.py`。

## 起動（`launch.py`）

- slug：探索 `defence-ai-lcx<番号>`、追試 `defence-ai-lcy<番号>`。lock は `controller_lc.lock`。
- **LC はどの controller にも枠を譲らない**。追試の E2C・EVFC・PD2C・RCC が `controller_lc.lock` を数えて LC へ譲るので、空き枠は LC が先に取る。

## 手順

凍結：`seed_audit.py` → `build.py` → `make_plan.py` → `test_check.py` → `test_projection.py` → `test_analyze.py` → `test_launch_retry.py`・`test_slot_gate.py` → `make_release.py` → commit・push → `nohup python3 -B control.py`。
- 完了は `all_cases_completion.json` → `python3 -B analyze.py`（`judge.judge_stage(records, 'exploration', 4因子の当たった行/試合)`）。`superior`／`noninferior` → 独立追試880（seed 28332001〜）、`stop_LC` → 次の案。
- 止まっていたら `python3 -B control.py`（POST済みのjobは再POSTしない）。期限 12/11 23:59 JST（`clock.json`）。
