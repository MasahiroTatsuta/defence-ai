# PD2 探索（L2＋PD、PD の候補の adapter の欠陥を直したもの、判定J3）の実行dir

- 設計：[pd2-design](../2026-12-06_pd2-design/design.md)（PD の設計 [design.md](../2026-12-06_pd-design/design.md) 1〜6章をそのまま使い、違いだけを書いたもの）。
- 判定式：[judge.py](../2026-12-06_pd-design/judge.py)（PD と同一bytes、SHA `3efb8c24…89ce`）。
- 実装：[pd2-source](../2026-12-06_pd2-source/README.md)。

PD探索（[pd-exploration](../2026-12-06_pd-exploration/result.md)）は、先頭jobの関門で不合格になり、判定なしで終わった。候補の adapter が、kill された弾の observables に無い `hasLaunched` を読んでいたため。
この実行dirは、PD探索と同じ Notebook・計測・controller・Host検査・起動の手順で、候補を直した PDL に替えたもの。

## 何を比べるか（PD と同じ）

- **腕**：
  - 土台 L2：提出ZIP `learnerr0_l2_v120_20261128_experimental.zip`（SHA 42157d50…、公開の①）。Kaggle側で提出の手順でZIPを作り直し、SHAの一致を確かめる。
  - 候補 PDL：`experiments/2026-12-06_pd2-source/PDL_candidate.zip`。PD の候補ZIPとの違いは `s1_adapter.py` の `_own_missiles` の数行だけ。
- **PD**：支援機（突破役でない機体）が自機の弾を撃ってから15秒以下のあいだ、次の2つを満たせば turn を推定目標から真後ろへ離れる方位にする。
  - ほかの規則が turn を変えていない。
  - 自機MWSが無い。
- **相手**：HS3・HK2・BMR・B26・A25（PD探索と同じmember・設定）と H（PDL対L2）。
- 1 unit＝22戦：
  - G：{L2, PDL} × {HS3, HK2, BMR, B26, A25} × {赤, 青}＝20戦。
  - H：PDL対L2 × {赤, 青}＝2戦。
  - job j は unit 2j・2j+1 の44戦。探索は30 unit（15job、660戦）。
- seed は `pd_seed_binding.json` で監査・予約した（探索 28341001〜030、追試 28342001〜040、実ZIP7 28346001〜007）。

## 記録と検査（PD と同じ）

- 規則の全行再計算：L2 は `l2_verify`（切り替え630秒）、PDL は `pd_verify` → `l2_verify` で行う。PDL の検査は次の3つ。
  - 記録した自機の弾から `pd_reference.decide` を再計算して照合する。
  - 「発射済み＝搭載−残弾」を照合する。
  - 自機の弾を、同じ行の NN の入力 friend_missile と照合する。
- **先頭job `exploration_0` の関門**（native の代わり）：次の2つを満たしてから、残り14jobを進める。再試行は2jobまで。
  - 44戦すべてが検査に合格し、どの規則も評価の例外0。
  - GブロックのPDLの20試合で、PD が当たった行が平均5.0行以上。PD探索の先頭jobの記録から作った見込みは約13.2行。

## 起動（`launch.py`）

- slug：探索 `defence-ai-pdy<番号>`、追試 `defence-ai-pdw<番号>`。lock：`controller_pd2.lock`。Notebook の出力名の接頭辞：`pd2e_`。
- **枠を譲る**：次の2つを満たす実行dirの数を k として、空き枠が 1+k 以上のときだけ起動する。値は各 attempt の `slot_policy.json` に残す。
  - その controller が動いている（`controller.lock`・`controller_evf.lock`・`controller_pd.lock`・`controller_rc.lock` のどれかを握っている）。
  - 未起動の job がある。
- 優先は E2L → EVF → RC → PD2。E2L の追試（E2C）は PD2 に譲る。
- **controller の起動は見張りが行う**：`tools/controller_supervisor.py` が、E2L・EVF が全jobを起動し終えた後に起動する。一覧を取る controller を同時に2つ程度に保つため（[429の記録](../2026-12-06_api-429/README.md)）。
- **入力の確認の通信の失敗**（PD探索の起動との違い）：attempt dir を作った後・POSTの前のデータセット・kernel の入力の確認が通信の失敗で落ちたとき。
  - POSTしていない attempt dir を `live/unposted_<attempt>_<UTC>/` へ移し、次の周回にやり直す（`live/input_retry.json`）。20回続いたら止まる。
  - 検査は `test_launch_retry.py`（`launch_retry_checks.json`）。

## 手順

1. 凍結：
   1. `seed_audit.py` → `build.py` → `make_plan.py`。
   2. `analyze.py` の `JUDGE_SHA256` を確かめる（PD と同じ値で固定済み）。
   3. `test_check.py`（`check_test.json`）→ `test_projection.py`（`local_checks.json`）→ `test_analyze.py` → `make_release.py`（`release.json`）。
   4. commit・push。
   5. 最新の実行dirから `terminal_cache.json` を写す。
2. 見張りが `python3 -B control.py` を起動する（上の「起動」を参照）。
3. 完了は `all_cases_completion.json` → `python3 -B analyze.py`（`judge.judge_stage(records, 'exploration', PDが当たった行/試合)`）。
   - `superior`／`noninferior` → 独立追試880（40 unit、seed 28342001〜）。
   - `stop_PDL` → 次の案（PD の設計 5章）。
   - LC の選び方は、この判定を PD の因子として読む（[lc-design](../2026-12-06_lc-design/design.md) の直し）。
4. 止まっていたら `python3 -B control.py` で再開する（POST済みの job は再POSTしない）。期限は 12/12 23:59 JST（`clock.json`）。
