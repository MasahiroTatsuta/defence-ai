# EVL 探索（L2＋EV1：前から来た誘導弾には機首側へ寄せて回避する、判定J3）の実行dir

設計・判定式：[design.md](../2026-12-05_ev1-design/design.md)・[judge.py](../2026-12-05_ev1-design/judge.py)（SHAは `release.json`、初回POST前に固定）。実装：[ev1-source](../2026-12-05_ev1-source/README.md)。
T1探索の準備（[t1-exploration](../2026-12-05_t1-exploration/)、V3の経路 `G2H_collapses` により起動せず）と同じNotebook・計測・controllerで、腕を L2・EVL に替えたもの。

- **腕**：土台 L2（提出ZIP `learnerr0_l2_v120_20261128_experimental.zip`、SHA 42157d50…、公開の①。Kaggle側で提出の手順でZIPを作り直し、SHAの一致を確かめる）、候補 EVL（`experiments/2026-12-05_ev1-source/EVL_candidate.zip`）。
- **相手**：速攻型 HS3・HK2（V2と同じmember）、BMR（配布BenchMarkの `args.json` だけ Random、V1・V3と同じbytes）、B26・A25（これまでの探索と同じ projection）、H（EVL対L2）。
- 1 unit＝22戦：G（{L2, EVL} × {HS3, HK2, BMR, B26, A25} × {赤, 青}＝20）＋H（EVL対L2 × {赤, 青}＝2）。job j は unit 2j・2j+1 の44戦。探索 30 unit（15job、660戦）。
- seed は `ev1_seed_binding.json`（312,748ファイル・ZIP内9,589項目で監査・予約済み、探索 28281001〜030、追試 28282001〜040、実ZIP7 28286001〜007）。
- 記録・検査：s1_worker・d1_replay・check_result、全API原票、公式制限、NN行動の厳密再生（相手がNNを持つ試合はこちらと相手の2つ、BMRは1つ）、相手のmemberの照合（`opponent_binding.json`）、
  規則の全行再計算（`helpers/s1_check.py`：L2 → `l2_verify`〈切り替え630秒〉、EVL → `ev1_verify` → `l2_verify`）。自機MWSの行では deploy が向けた方位が「背にする方位＋evasion_turnTable[適用した turn]」と一致すること（EV1で変えた turn が飛び方へ届いたこと）。
- 先頭job `exploration_0` の全回収・Host独立検査（GブロックのEVLの20試合で、EV1が当たった行が平均1.5行以上）に合格してから、残り14jobを最大5並列（`python3 -B control.py`）。再試行は2jobまで。期限 12/09 23:59 JST（`clock.json`）。
- 完了は `all_cases_completion.json` → `python3 -B analyze.py`（`judge.judge_stage`）。`superior`／`noninferior` → 独立追試880（40 unit）、`stop_EVL` → 次の案。止まっていたら `python3 -B control.py`（POST済みのjobは再POSTしない）。回収の停止は `tools/recovery_stall_watch.py` でも見張る。

凍結の手順：`seed_audit.py`（済み）→ `build.py` → `make_plan.py` → `analyze.py` の `JUDGE_SHA256` を固定 → `test_check.py`（`check_test.json`）→ `test_projection.py`（`local_checks.json`）→ `test_analyze.py` → `make_release.py`（`release.json`）→ commit・push → `control.py`。
