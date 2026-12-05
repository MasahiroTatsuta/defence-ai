# EVF（回避の向きを1秒ごとに決め直す）の実装と手元検査

設計・判定式は [../2026-12-05_evf-design/design.md](../2026-12-05_evf-design/design.md)（判定 J3、`judge.py` SHA `ebe02984…d512`、検査84項目）。
新しい対戦0・POST0。性能・Kaggle上での動作（native互換）は未確認です。

## EVF とは

R0の Agent は、行動（turn・pitch など）を3秒ごとの `deploy` で決め、機体への指令は1秒ごとの `control` で出します。
自機MWS（誘導弾の警報）が出ている機体の回避の向きは、`deploy` の時刻の警報の方向から計算した値を、次の `deploy` まで最大3秒使い続けます。
記録では、警報が最初に出た `deploy` から撃墜までが3〜12秒の機体が77%あり、警報の出始めの数秒の遅れと向きの古さが大きいと見ました。

EVF は、`control`（1秒ごと）で自機MWSがある機体の回避の向きを、**その時刻の警報の方向で、`deploy` と同じ式で計算し直します**。

- 直前の `deploy` が回避していた機体（更新の行）：`deploy` が決めた turn・pitch（EV1の後）を使い、方向だけ今の警報で計算し直す。
- 直前の `deploy` の時点では警報が無く、その後に警報が出た機体（早まった行）：最初の行で turn を決め（NN の turn に、EV1 の旗があれば EV1）、次の `deploy` まで同じ turn を保つ。pitch は NN の値。
- `deploy` と同じ時刻の行は変えない（記録のために計算だけする）。警報が無い行・方向の和が退化した行・例外は変えない。
- `deploy` の行動・判断・`last_action_obs` は変えない。hook は `control()` の `extractEnemyMissileObservables()` の直後の1か所。

## 候補ZIP（Git対象外）

| 候補 | 中身 | SHA256 | bytes | 土台との差 |
|---|---|---|---|---|
| `EVF_candidate.zip` | EVL＋EVF | `677c7990…9c89` | 4,038,732 | EVLの候補ZIP（`9ec34534…26d8`）と `R8ContestPyAgentSample01.py`（control の hook）・`evf_reference.py`（追加）・`s1_adapter.py`・`s1_arm.py` |
| `LF_candidate.zip` | L2＋EVF（EV1なし） | `15c10a95…97a6` | 4,038,670 | L2の提出ZIP（`42157d50…97bc4`）と agent・`s1_adapter.py`・`s1_arm.py`、参照ファイル（e1/ev1/evf/g2/q2/s3/t1） |

どちらを測るかは EVL 探索の判定で決めます（`superior`／`noninferior` → EVL 対 EVF、`stop_EVL` → L2 対 LF）。
作り方は `package.py`（E2 の source と同じ手順、上書きはしない）、SHA と member は `candidate_manifest.json`。

## ファイル

- `helpers/evf_reference.py`：方向の和の逆向きの方位＋ずらし・pitch から向きを出す純粋な参照（stdlibのみ）。
- `helpers/s1_adapter.py`：E2 の adapter に EVF（`control_evasion`、`_evf_one`、`_evf_remember`）を足したもの。E2 から消した行は docstring の末尾1行だけ。
- `helpers/s1_arm.py`：手元の既定（L2 の旗＋`EVASION_TOWARD_NOSE`＋`EVASION_FAST`）。ほかの helpers は E2 と同一bytes。
- `verify/evf_verify.py`：Host 検査器（control の記録 `evf_control.jsonl.xz` を、同じ試合の deploy の記録と突き合わせて全行を再計算）。
- `test_agent.py` → `local_checks.json`、`test_l2_base.py` → `l2_base_checks.json`、`test_verify.py` → `verify_checks.json`。

## 手元検査の結果

**`test_agent.py`（`local_checks.json`、合格）**
- deploy の行動・判断が E2 の adapter と一致：旗の組 {L2, EVL, E2L, G2H} で 7,680 通り（EVF の記憶の中身も確認）。
- control の総当たり：43,200 通り（deploy 960 回 × 1秒後・2秒後の警報と機首の方位）。deploy と同じ時刻 40,320 行、更新 59,136 行、早まった最初の行 2,688 行（うち EV1 で turn が変わる 504 行）、続く行 1,536 行、退化 7,200 行、警報なし 18,720 行。すべて独立に書いた式と一致。
- 実 R0 の `control()`（ast で取り出した本物の関数、戦域逸脱の補正は回転のスタブ）を通した 1,152 通り：当てた 1,632 行すべてが機体への指令まで届く。旗 off は EVL の Agent と一致、deploy と同じ時刻は変わらない。
- 変異13種をすべて検出（deploy の時刻にも当てる、更新の行に NN の turn、早まった turn を毎行決め直す、最初の行に EV1 を当てない、turn を保たない、警報の無い行にも当てる、機首の方位0、ずらしの符号、pitch 0、誘導弾へ向かう、最初の航跡だけ、hook を戦域逸脱の補正の後に置く ほか）。失敗の扱い13項目、参照の単体22項目。
- 提出用モジュールは航跡の真値を参照しない。import は stdlib（math）だけ。

**`test_l2_base.py`（`l2_base_checks.json`、合格）**
- LF の旗を置いた adapter の deploy（行動・判断・EVF の記憶）が、L2 の提出ZIPの adapter（ZIPから読んだbytes）と 19,008 通りで完全に一致（守りの切り替え630秒の前後、高度2,000m、自機MWSあり・なし）。
- 実R0の deploy（ast で取り出した関数）を L2・LF の Agent で動かして 720 通りで出力が一致。
- 候補ZIPの旗（LF＝L2＋`EVASION_FAST`、EVF＝L2＋`EVASION_TOWARD_NOSE`＋`EVASION_FAST`）、adapter・reference が helpers と同じbytes、LF・EVF の Agent は同じbytesで、L2 の Agent に control の hook とその import を足したもの。

**`test_verify.py`（`verify_checks.json`、合格）**
- V3 の L2×BMR の実記録32試合：自機MWSがあった deploy 2,020 行で、EVF の参照の式が Kaggle の実際の `deploy` の `dstDir` を最大 3.9e-16 で再現（検査器の許容は 1e-9）。
- この実記録の deploy の行から独立に作った control の記録（合成、6,434 行）を、LF・EVF（EV1 を独立に当てた写し）の両方で検査器が合格させる。
- 違反35種を拒否（向きの 1e-9 のずれ、kind の付け替え、deploy の時刻に当てる、記憶の食い違い、保つ turn の食い違い、deploy の時刻の行の欠け、invalid、`before_dir` の食い違い、時刻のずれ、退化の偽り、`deploy` の記録の `dstDir` の食い違い、行の重複、Agent の取り違え、EV1 の記録の食い違い・欠け ほか）。

## 凍結前の変更（12/05 22時台）

- 探索dirの外部trace（`s1_probe`）と検査器 `evf_verify` から、機体への指令（`command_dir`、`agent.commands` から読む値、診断のみ）を外しました。`agent.commands` はシミュレータの C++ の json で、`get(key)` は中身が object のときだけ使え、そうでないと TypeError になり試合が止まるためです。検査器は control の行の項目が `kind・agent・team・record・post_dir` だけであることを確かめます。`test_verify.py` を流し直して合格（違反35種拒否、実記録の deploy の再現 3.9e-16）。候補ZIPの中身は変わりません。

## 主張しないこと

- Kaggle 上で control の hook が動くこと（native 互換）は未確認です。探索の先頭job（44戦）が最初の確認になります（設計4章の関門：Gブロックの候補20試合で早まった行が平均1.0行以上）。
- 性能（得点・勝率）は未測定です。記録からは「警報への反応の遅れ」の効果そのものは推定できません（記録は3秒ごとの deploy の行だけ）。

## 次の作業

EVL 探索の判定が出たら組（EVL・EVF か L2・LF）を決め、E2 の探索 dir を元に EVF の探索 dir を作ります：
`s1_probe` の control の包み（`evf_control.jsonl.xz`）、`verify.py` に `evf_verify` と先頭jobの関門、`analyze.py` に `JUDGE_SHA256` と組、slug `defence-ai-fx<番号>`（追試は `defence-ai-fc<番号>`）、seed 28301001〜030 の監査・予約、`make_plan`・手元検査・`release.json`、期限 12/10 23:59 JST。
