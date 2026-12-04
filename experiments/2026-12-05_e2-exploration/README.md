# E2L 探索（L2＋E2：相手護衛へは30km以内でだけ撃つ、判定J3）の実行dir

設計・判定式：[design.md](../2026-12-05_e2-design/design.md)・[judge.py](../2026-12-05_e2-design/judge.py)（SHAは `release.json`、初回POST前に固定）。実装：[e2-source](../2026-12-05_e2-source/README.md)。
EVL探索（[ev1-exploration](../2026-12-05_ev1-exploration/README.md)、実行中）と同じNotebook・計測・controllerで、腕を L2・E2L に替え、起動（`launch.py`）だけをEVLと並行して動かせるようにしたもの。

- **腕**：土台 L2（提出ZIP `learnerr0_l2_v120_20261128_experimental.zip`、SHA 42157d50…、公開の①。Kaggle側で提出の手順でZIPを作り直し、SHAの一致を確かめる）、候補 E2L（`experiments/2026-12-05_e2-source/E2L_candidate.zip`）。
- **相手**：速攻型 HS3・HK2（V2と同じmember）、BMR（配布BenchMarkの `args.json` だけ Random、V1・V3と同じbytes）、B26・A25（これまでの探索と同じ projection）、H（E2L対L2）。
- 1 unit＝22戦：G（{L2, E2L} × {HS3, HK2, BMR, B26, A25} × {赤, 青}＝20）＋H（E2L対L2 × {赤, 青}＝2）。job j は unit 2j・2j+1 の44戦。探索 30 unit（15job、660戦）。
- seed は `e2_seed_binding.json`（312,922ファイル・ZIP内9,743項目で監査・予約済み、探索 28291001〜030、追試 28292001〜040、実ZIP7 28296001〜007）。
- 記録・検査：s1_worker・d1_replay・check_result、全API原票、公式制限、NN行動の厳密再生（相手がNNを持つ試合はこちらと相手の2つ、BMRは1つ）、相手のmemberの照合（`opponent_binding.json`）、
  規則の全行再計算（`helpers/s1_check.py`：L2 → `l2_verify`〈切り替え630秒〉、E2L → `e2_verify` → `l2_verify`）。どちらの腕も、E2が変えるのは target だけ（自機MWSの行も turn は L2 の規則どおり）。
- 先頭job `exploration_0` の全回収・Host独立検査（GブロックのE2Lの20試合で、E2が当たった行が平均20行以上）に合格してから、残り14jobを進める（`python3 -B control.py`）。再試行は2jobまで。期限 12/10 23:59 JST（`clock.json`）。
- **EVLとの並行**（`launch.py`）：
  - slugは別の接頭辞 `defence-ai-e2x<番号>`（追試は `defence-ai-e2c<番号>`）。EVLのcontrollerの番号の取り方（`defence-ai<数字>`）と重ならない。
  - ほかの実行dirのcontrollerが動いていて（`controller.lock` が握られている）、まだ起動していないjobがあるあいだは、空き枠が2以上のときだけ起動する（最後の1枠はEVLへ譲る）。判断は各起動の `job01/slot_policy.json` に残す。
  - POST前のfreezeコミットが、ほかのcontroller・手元の作業のgitと同時になって `index.lock` で失敗したときだけ、3秒おきに20回まで同じコマンドをやり直す（ほかの理由の失敗はそのまま止まる）。
- 完了は `all_cases_completion.json` → `python3 -B analyze.py`（`judge.judge_stage`）。`superior`／`noninferior` → 独立追試880（40 unit）、`stop_E2L` → 次の案。止まっていたら `python3 -B control.py`（POST済みのjobは再POSTしない）。回収の停止は `tools/recovery_stall_watch.py` でも見張る。

凍結の手順：`seed_audit.py`（済み）→ `build.py` → `make_plan.py` → `analyze.py` の `JUDGE_SHA256`（固定済み）→ `test_check.py`（`check_test.json`）→ `test_projection.py`（`local_checks.json`）→ `test_analyze.py` → `make_release.py`（`release.json`）→ commit・push → `control.py`。
