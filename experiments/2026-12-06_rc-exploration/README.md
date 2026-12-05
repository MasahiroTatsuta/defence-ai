# RC 探索（L2＋RC：低い相手戦闘機へは RNorm .3 以下まで撃たない、判定J3）の実行dir

設計・判定式：[design.md](../2026-12-06_rc-design/design.md)・[judge.py](../2026-12-06_rc-design/judge.py)（SHA `2343d8f2…be78`、`release.json` で初回POST前に固定）。実装：[rc-source](../2026-12-06_rc-source/README.md)。根拠：[design.md 1章](../2026-12-06_rc-design/design.md)・[evidence/](../2026-12-06_rc-design/evidence/)。
PD探索（[pd-exploration](../2026-12-06_pd-exploration/README.md)）と同じNotebook・計測・controller・Host検査・起動の手順で、腕を L2・RCL に替えたもの。

## 何を比べるか

- **腕**：土台 L2（提出ZIP `learnerr0_l2_v120_20261128_experimental.zip`、SHA 42157d50…、公開の①。Kaggle側で提出の手順でZIPを作り直し、SHAの一致を確かめる）、候補 RCL（`experiments/2026-12-06_rc-source/RCL_candidate.zip`、SHA aea41518…2c9d）。
- **RC**：どの戦闘機も、ほかのすべての規則の後の標的（target）が相手護衛と識別されない航跡で、その高度が8,000m未満で、NN の選んだ射撃閾値が .3 より大きい（.4・.5）行では、射撃閾値を .3 にする（射撃閾値だけ）。
- **相手**：速攻型 HS3・HK2（V2と同じmember）、BMR（配布BenchMarkの `args.json` だけ Random、V1・V3と同じbytes）、B26・A25（これまでの探索と同じ projection）、H（RCL対L2）。
- 1 unit＝22戦：G（{L2, RCL} × {HS3, HK2, BMR, B26, A25} × {赤, 青}＝20）＋H（RCL対L2 × {赤, 青}＝2）。job j は unit 2j・2j+1 の44戦。探索 30 unit（15job、660戦）。
- seed は `rc_seed_binding.json`（337,143ファイル・ZIP内10,254項目で監査・予約：探索 28321001〜030、追試 28322001〜040、実ZIP7 28326001〜007）。

## 記録と検査

- PD探索と同じ：s1_worker・d1_replay・check_result、全API原票、公式制限（1手3秒・7.5GiB）、NN行動の厳密再生（相手がNNを持つ試合はこちらと相手の2つ、BMRは1つ）、相手のmemberの照合（`opponent_binding.json`）、相手Agentの設定。
- **規則の全行再計算**（`helpers/s1_check.py`）：L2 → `l2_verify`〈切り替え630秒〉、RCL → `rc_verify` → `l2_verify`（射撃閾値をRCの前へ戻した行）。
  - RCの記録（NN の射撃閾値・適用した射撃閾値・最後の target・標的の高度・護衛の印・理由）を、記録した航跡から純粋な参照 `rc_reference.decide` で全行再計算して照合する（高度は1e-9m以内）。
  - **発射した行はすべて、標的の RNorm（同じ行の NN の入力 friend_enemy_relative の自機の欄、`calls.jsonl.xz`、R0 の Agent が deploy と同じ native の関数 `calcRNorm` で作った値）が適用した閾値以下**であること（許容1e-5）。RCが当たり標的の RNorm が .3 を超える行では発射していないこと（RCの閾値が deploy へ届いたこと）。
  - どちらの腕も、RC は射撃閾値だけを変え、turn・pitch・射撃間隔は L2 の規則どおり（RCL は target と射撃閾値以外を変えない）。どちらの腕にも pd・e1・s3・g2・t1・ev1 の記録が無く、L2 には rc の記録が無いこと。
- **先頭job `exploration_0` の関門**（native の代わり、design.md 4章）：44戦すべてが上の検査に合格し、GブロックのRCLの20試合でRCが当たった行が平均10行以上（見込み 約22行）。合格してから残り14jobを進める。再試行は2jobまで。

## 起動（並行用、`launch.py`）

- slug は別の接頭辞：探索 `defence-ai-rcx<番号>`、追試 `defence-ai-rcc<番号>`（EVL の `defence-ai<数字>`、E2 の `defence-ai-e2x/e2c`、EVF の `defence-ai-fx/fc`、PD の `defence-ai-pdx/pdc` と重ならない）。
- **枠を譲る**：ほかの実行dirの controller（`controller.lock`・`controller_evf.lock`・`controller_pd.lock`・`controller_rc.lock`）が動いていて未起動の job がある実行dirの数を k とすると、空き枠が 1+k 以上のときだけ起動する。lock は `controller_rc.lock`（E2・EVF・PD の起動からは RC が見えず、どれも先に枠を取る。優先は E2L → EVF → PD → RC）。値は各 attempt の `slot_policy.json`。
- POST前のfreezeコミットは、`index.lock` の失敗のときだけ3秒おきに20回までやり直す。POST前の空き枠の確認（一覧）の通信の失敗は、20回続くまでは「枠が無い」と同じ扱いで次の周回にやり直す（`live/listing_retry.json`）。

## 手順

凍結：`seed_audit.py` → `build.py` → `make_plan.py` → `analyze.py` の `JUDGE_SHA256`（固定済み）→ `test_check.py`（`check_test.json`）→ `test_projection.py`（`local_checks.json`）→ `test_analyze.py` → `make_release.py`（`release.json`）→ commit・push → 最新の実行dirから `terminal_cache.json` を写す → `python3 -B control.py`。

- 完了は `all_cases_completion.json` → `python3 -B analyze.py`（`judge.judge_stage(records, 'exploration', RCが当たった行/試合)`）。`superior`／`noninferior` → 独立追試880（40 unit、seed 28322001〜）、`stop_RCL` → 次の案（design.md 5章）。
- 止まっていたら `python3 -B control.py`（POST済みのjobは再POSTしない）。回収の停止は `tools/recovery_stall_watch.py` でも見張る。期限 12/11 23:59 JST（`clock.json`）。
