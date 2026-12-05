# PD 探索（L2＋PD：撃った支援機は15秒間、目標に背を向ける、判定J3）の実行dir

設計・判定式：[design.md](../2026-12-06_pd-design/design.md)・[judge.py](../2026-12-06_pd-design/judge.py)（SHA `3efb8c24…89ce`、`release.json` で初回POST前に固定）。実装：[pd-source](../2026-12-06_pd-source/README.md)。根拠：[誘導状態の調査](../2026-12-05_guidance-mining/result.md)。
E2L探索（[e2-exploration](../2026-12-05_e2-exploration/README.md)）と同じNotebook・計測・controller・Host検査で、腕を L2・PDL に替え、起動（`launch.py`）は EVF探索（[evf-exploration](../2026-12-05_evf-exploration/README.md)）の並行用の手順にしたもの。

## 何を比べるか

- **腕**：土台 L2（提出ZIP `learnerr0_l2_v120_20261128_experimental.zip`、SHA 42157d50…、公開の①。Kaggle側で提出の手順でZIPを作り直し、SHAの一致を確かめる）、候補 PDL（`experiments/2026-12-06_pd-source/PDL_candidate.zip`、SHA dde77467…a361）。
- **PD**：S1の突破役でない支援機が、自機の誘導弾を撃ってから15秒以内（飛翔時間15秒以下の自機の弾が生きている間）で、自機MWSが無く、ほかの規則が turn を変えていない行では、turn を最新の自機の弾の推定目標から真後ろへ離れる向きへ変える（turn だけ）。
- **相手**：速攻型 HS3・HK2（V2と同じmember）、BMR（配布BenchMarkの `args.json` だけ Random、V1・V3と同じbytes）、B26・A25（これまでの探索と同じ projection）、H（PDL対L2）。
- 1 unit＝22戦：G（{L2, PDL} × {HS3, HK2, BMR, B26, A25} × {赤, 青}＝20）＋H（PDL対L2 × {赤, 青}＝2）。job j は unit 2j・2j+1 の44戦。探索 30 unit（15job、660戦）。
- seed は `pd_seed_binding.json`（監査・予約：探索 28311001〜030、追試 28312001〜040、実ZIP7 28316001〜007）。

## 記録と検査

- E2L探索と同じ：s1_worker・d1_replay・check_result、全API原票、公式制限（1手3秒・7.5GiB）、NN行動の厳密再生（相手がNNを持つ試合はこちらと相手の2つ、BMRは1つ）、相手のmemberの照合（`opponent_binding.json`）、相手Agentの設定。
- **規則の全行再計算**（`helpers/s1_check.py`）：L2 → `l2_verify`〈切り替え630秒〉、PDL → `pd_verify` → `l2_verify`（turn をPDの前へ戻した行）。
  - PDの記録（自機の生きている発射済みの弾の飛翔時間・推定目標の位置、発射済みの数・搭載の数）を、純粋な参照 `pd_reference.decide` で全行再計算して照合する。
  - **記録した自機の弾を、同じ行の NN の入力 friend_missile（`calls.jsonl.xz`、R0 の Agent が作った値）と照合する**（飛翔時間 1e-4秒、位置 水平0.1m・高度0.01m。16発の欄が埋まっているときだけ、それより新しい弾を許す）。発射済みの数は「搭載の数−残弾」と一致すること（`pd-source/ammo_checks.json` で実記録の57,904区間を確かめた）。
  - PDが当たった行は、自機MWSが無く、ほかの規則が turn を変えていない支援機の行で、機体基準への変換（記録した基底）と turn 表の最も近い値を独立に確かめる。deploy が実際に向けた方位（`last_action_obs[0]`）が適用した turn と一致することも全行で確かめる（PDの turn が出力へ届いたこと）。
  - どちらの腕にも e1・s3・g2・t1・ev1 の記録が無く、L2 には pd の記録が無いこと。
- **先頭job `exploration_0` の関門**（native の代わり、design.md 4章）：44戦すべてが上の検査に合格し、GブロックのPDLの20試合でPDが当たった行が平均5行以上（見込み 約11行）。合格してから残り14jobを進める。再試行は2jobまで。

## 起動（並行用、`launch.py`）

- slug は別の接頭辞：探索 `defence-ai-pdx<番号>`、追試 `defence-ai-pdc<番号>`（EVL の `defence-ai<数字>`、E2 の `defence-ai-e2x/e2c`、EVF の `defence-ai-fx/fc` と重ならない）。
- **枠を譲る**：ほかの実行dirの controller（`controller.lock`・`controller_evf.lock`・`controller_pd.lock`）が動いていて未起動の job がある実行dirの数を k とすると、空き枠が 1+k 以上のときだけ起動する。lock は `controller_pd.lock`（E2・EVF の起動からは PD が見えず、どちらも先に枠を取る。優先は E2L → EVF → PD）。値は各 attempt の `slot_policy.json`。
- POST前のfreezeコミットは、`index.lock` の失敗のときだけ3秒おきに20回までやり直す。POST前の空き枠の確認（一覧）の通信の失敗は、20回続くまでは「枠が無い」と同じ扱いで次の周回にやり直す（`live/listing_retry.json`）。

## 手順

凍結：`seed_audit.py` → `build.py` → `make_plan.py` → `analyze.py` の `JUDGE_SHA256`（固定済み）→ `test_check.py`（`check_test.json`）→ `test_projection.py`（`local_checks.json`）→ `test_analyze.py` → `make_release.py`（`release.json`）→ commit・push → 最新の実行dirから `terminal_cache.json` を写す → `python3 -B control.py`。

- 完了は `all_cases_completion.json` → `python3 -B analyze.py`（`judge.judge_stage(records, 'exploration', PDが当たった行/試合)`）。`superior`／`noninferior` → 独立追試880（40 unit、seed 28312001〜）、`stop_PDL` → 次の案（design.md 5章）。
- 止まっていたら `python3 -B control.py`（POST済みのjobは再POSTしない）。回収の停止は `tools/recovery_stall_watch.py` でも見張る。期限 12/10 23:59 JST（`clock.json`）。
