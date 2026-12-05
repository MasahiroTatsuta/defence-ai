# EVF 探索（回避の向きを1秒ごとに決め直す、判定J3）の実行dir

設計・判定式：[design.md](../2026-12-05_evf-design/design.md)・[judge.py](../2026-12-05_evf-design/judge.py)（SHA `ebe02984…d512`、`release.json` で初回POST前に固定）。実装：[evf-source](../2026-12-05_evf-source/README.md)。
EVL探索（[ev1-exploration](../2026-12-05_ev1-exploration/README.md)）と同じNotebook・計測・controller・Host検査に、EVF の control の記録と検査を足し、起動は E2L探索（[e2-exploration](../2026-12-05_e2-exploration/README.md)）の並行用の手順にしたもの。

## 何を比べるか

- **組は EVL探索の判定で決まる**（`pair.py`、design.md 2章）。凍結（`build.py`）のときに `pair.json` へ固定する。
  - `superior`／`noninferior` → 土台 **EVL**（`experiments/2026-12-05_ev1-source/EVL_candidate.zip`）、候補 **EVF**（`experiments/2026-12-05_evf-source/EVF_candidate.zip`、EVL＋EVF）。
  - `stop_EVL` → 土台 **L2**（提出ZIP、SHA 42157d50…、Kaggle側で提出の手順でZIPを作り直しSHAを照合）、候補 **LF**（`experiments/2026-12-05_evf-source/LF_candidate.zip`、L2＋EVF）。
- **相手**：速攻型 HS3・HK2（V2と同じmember）、BMR（配布BenchMarkの `args.json` だけ Random、V1・V3と同じbytes）、B26・A25（これまでと同じ projection）、H（候補 対 土台）。
- 1 unit＝22戦：G（{土台, 候補} × {HS3, HK2, BMR, B26, A25} × {赤, 青}＝20）＋H（候補 対 土台 × {赤, 青}＝2）。job j は unit 2j・2j+1 の44戦。探索 30 unit（15job、660戦）。
- seed は `evf_seed_binding.json`（326,528ファイル・ZIP内9,898項目で監査・予約済み、衝突0）：探索 28301001〜030、追試 28302001〜040、実ZIP7 28306001〜007。

## 記録と検査

- EVL探索と同じ：全API原票、公式制限（1手3秒・7.5GiB）、腕の組立てと全memberのSHA、相手のmemberの照合（`opponent_binding.json`）、相手Agentの設定、NN行動の厳密再生、規則の全行再計算（deploy の行：L2・LF → `l2_verify`〈切り替え630秒〉、EVL・EVF → `ev1_verify` → `l2_verify`）。
- **control の記録（候補だけ）**：`helpers/s1_probe.py` が Agent の `control()` と、その中の EVF の hook（`s1_adapter.control_evasion`）を包み、hook の記録と control 後の `actionInfo.dstDir`（`post_dir`）を `evf_control.jsonl.xz` に1行ずつ残す。hook の前後で乱数の状態が変わらないことも毎回確かめる。
  - Host検査器 `helpers/evf_verify.py`（evf-source の `verify/` と同じbytes）が、同じ試合の deploy の記録と突き合わせて全行を再計算する（`helpers/s1_check.py` の `evf_rows`）。deploy と同じ時刻の行は、Kaggle の実際の deploy の `dstDir` を EVF の式が 1e-9 以内で再現すること。
  - 土台の記録は control の行0・hook 0回。
  - 機体への指令（`agent.commands`、C++ の json）は読まない。中身が object でないと `get` が TypeError になり試合が止まるため（凍結前に設計から外した。判定・検査には使わない値）。
- **先頭job `exploration_0` の関門**（native の代わり、design.md 4章）：44戦すべてが上の検査に合格し、Gブロックの候補の20試合で早まった行（警報の出始めに向きを決め直して当てた行）が平均1.0行以上。合格してから残り14jobを進める。再試行は2jobまで。

## 起動（並行用、`launch.py`）

- slug は別の接頭辞：探索 `defence-ai-fx<番号>`、追試 `defence-ai-fc<番号>`（EVL の `defence-ai<数字>`、E2 の `defence-ai-e2x/e2c<番号>` と重ならない）。
- **枠を譲る**：ほかの実行dirの controller が動いていて未起動の job がある実行dirの数を k とすると、空き枠が 1+k 以上のときだけ起動する（同じ一覧を見たほかの controller がそれぞれ1件POSTしても同時5枠を越えない）。design.md 6章の「2以上」は、待っている実験が E2L の1つのときの値。lock は `controller_evf.lock`（E2 の起動は `controller.lock` だけを数えるので EVF が見えず、E2 が先に枠を取る）。値は各 attempt の `slot_policy.json`。
- POST前のfreezeコミットは、`index.lock` の失敗のときだけ3秒おきに20回までやり直す（E2と同じ）。
- **空き枠の確認（一覧）の一時的な失敗**：POST前・attempt dir を作る前の一覧の取得が通信の失敗（HTTPError などの OSError・一覧の不完全）で落ちたときは、20回続くまでは「枠が無い」と同じ扱いで次の周回にやり直す（`live/listing_retry.json`）。12/05 15:35 JST に EVL・E2L の controller が一覧の HTTPError で止まった件への対処。POST 以降の失敗の扱いは変えない。

## 手順

凍結（EVL探索の `analysis.json` が出てから）：`seed_audit.py`（済み）→ `build.py`（`pair.json` を固定）→ `make_plan.py` → `analyze.py` の `JUDGE_SHA256` を固定 → `test_check.py`（`check_test.json`）→ `test_projection.py`（`local_checks.json`）→ `test_analyze.py` → `make_release.py`（`release.json`）→ commit・push → 最新の実行dirから `terminal_cache.json` を写す → `python3 -B control.py`。

- 凍結の前の試し：`trial_pairs.py` が2つの組の両方で、この実行dirの写し（仮の判定ファイル）を使って上の手順（`make_release.py` まで）を通す（`trial_pairs.json`）。写しは終わったら消し、結果は本物の凍結に使わない。
- 完了は `all_cases_completion.json` → `python3 -B analyze.py`（`judge.judge_stage(records, 'exploration', 早まった行/試合, (土台, 候補))`）。`superior`／`noninferior` → 独立追試880（40 unit、seed 28302001〜）、`stop_EVF` → 次の案（design.md 5章）。
- 止まっていたら `python3 -B control.py`（POST済みのjobは再POSTしない）。回収の停止は `tools/recovery_stall_watch.py` でも見張る。期限 12/10 23:59 JST（`clock.json`）。
