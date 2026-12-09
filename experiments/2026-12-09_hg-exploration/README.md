# HG 探索660（L2 対 HGL、判定J3）の実行dir

- 設計・判定式：[hg-design](../2026-12-08_hg-design/design.md)・[judge.py](../2026-12-08_hg-design/judge.py)（SHA `74c7f209…6d64`）。実装：[hg-source](../2026-12-08_hg-source/README.md)（候補ZIP `HGL_candidate.zip` SHA `afa2fc6a…`）。
- 腕：土台 L2（提出ZIP）・候補 HGL（L2＋HG：速攻型の相手を見た機体は、守り役を630秒を待たずに置き、高度12,000mに保つ）。
- 相手：速攻型 HS3・HK2、BMR、B26・A25（G）と、HGL 対 L2（H）。1 unit＝22戦、探索は30 unit（15job×44戦＝660戦）。
- seed：`hg_seed_binding.json`（監査・予約済み）の探索 28351001〜030。追試は 28352001〜040、実ZIP7は 28356001〜007。
- 期限：2026-12-12 23:59 JST（`clock.json`）。前段の関門：V3 の経路 `G2H_collapses`（E2L・EVF・PDL・RCL の探索と同じ）。

## RC追試dir（experiments/2026-12-08_rc-confirmation）との違い
- `stage.py`：PHASE exploration・30 unit・前段の関門（V3 の経路）・期限。`clock.json`：期限。
- `control.py`：lock 名 `controller.lock`。凍結済みの追試4本（E2C・EVFC・PD2C・RCC）はこの lock を数えて HG に枠を譲る（コードは変えない）。
- `launch.py`：slug の接頭辞 `defence-ai-hgx`（追試 `-hgy`）、`LOCK_NAMES` は LC（`controller_lc.lock`・`controller_lcc.lock`）だけ＝ HG は LC にだけ譲る。freezeコミットの文言（HG）。手順（slot_gate・入力の確認のやり直し）は同じ。
- `build.py`：腕 L2・HGL、候補は hg-source の ZIP（L2 との違いは12ファイル：adapter・arm・参照10個〈hg_reference を含む〉）。凍結物は `hg_source.zip`・`hg_helpers.zip`・`hg_opponents.json`。
- `helpers/s1_probe.py`：腕の定数に `RAID_GUARD`。HGL で変わってよい項目は turn・target・pitch。
- `helpers/s1_check.py`：HGL は `hg_verify.check_match(·,'HGL')`（機体ごとの引き金の再計算、働いている行の G2H の高度保持と630秒より前の L1、その後 L2 の検査）。`rc_verify`・`rc_reference` は外し、`hg_verify`・`hg_reference` を足した（hg-source/verify と同一bytes）。
- `verify.py`：規則の集計の確認を HG に、先頭jobの関門を仕組みの確認 (a)〜(c)（`judge.mechanism_check`、値は `mechanism_values`）に替えた。
- `analyze.py`：judge へ渡す値を仕組みの確認の3つの値に替えた。補助集計に引き金の割合・時刻・保持の行。
- `make_plan.py`・`make_release.py`・`seed_audit.py`：名前（HG）・seed・前段の関門。
- `test_check.py`：記録を RC探索の L2 の実記録（5相手、速攻型を含む）にし、HG を当てはめた写しで確かめる。`test_projection.py`・`test_analyze.py`：HG の値に替えた。

## 手順
1. seed 監査（`seed_audit.py`）→ `build.py`（凍結）→ `make_plan.py` → `test_check.py` → `test_projection.py`（`local_checks.json`）→ `test_analyze.py`・`test_launch_retry.py`・`test_slot_gate.py` → `make_release.py`（`release.json`）→ commit・push。
2. controller は見張り（`tools/controller_supervisor.py`）に入れて起動する。LC にだけ枠を譲る。
3. 先頭job（exploration_0）の関門：全回収・Host独立検査・仕組みの確認 (a)〜(c)。合格で残り14jobを最大5並列。
4. 完了は `all_cases_completion.json` → `python3 -B analyze.py`。`superior`／`noninferior` → HG 追試880（このdirの写し、stage.py だけ変える）。
5. 止まっていたら `python3 -B control.py` で再開（POST済みの job は再POSTしない）。
