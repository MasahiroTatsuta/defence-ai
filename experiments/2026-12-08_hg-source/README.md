# HGL（L2＋HG）の実装と手元検査

設計・判定式：[design.md](../2026-12-08_hg-design/design.md)・[judge.py](../2026-12-08_hg-design/judge.py)（SHA `74c7f209…6d64`）。新しい対戦0、POST0。

## 候補ZIP
- **HGL**＝L2（公開の①、提出ZIP SHA 42157d50…97bc4）＋HG：`HGL_candidate.zip`（Git対象外）、SHA `afa2fc6a60a6d519bca0cb2feebd1e0ca4ada20c479137c01b0d5c877d135ecf`、4,047,285 bytes。`package.py` が作る（`candidate_manifest.json`）。
- L2の提出ZIPとの差：`s1_adapter.py`・`s1_arm.py`（`RAID_GUARD = True` と説明1文を足しただけ）と、参照の追加（e1・ev1・evf・g2・pd・q2・rc・s3・t1 の `*_reference.py`〈RCLの候補ZIPと同じbytes〉と新しい `hg_reference.py`）。Agent本体・重み・設定は L2 と同じbytes。
- adapter は RCL の候補ZIPの adapter に HG の関数（`_raid_trigger`・`_raid_hold`）と段を足したもの。消した行は docstring の閉じ1行と、守り役の評価の条件の1行（`_guard_station` で「HG が働いている行は切り替え時刻より前でも評価」を足した）だけ。

## HG の段（adapter）
- 引き金の状態は**機体（Agent）ごと**（R0 は1機1 Agent）。`reset_agent` で初期化し、Q1・E1・Q2 の後（L1/L2 の前）に行ごとに `hg_reference.step` で進める。評価に失敗した行は状態を進めず invalid を記録する。`decision['hg']` を全行に残す。
- 働いている行：`_guard_station` が630秒より前でも `l1_reference.decide` を評価し、L1/L2 の後で `_raid_hold` が守り役（自機MWSなし）の pitch を高度12,000m保持にする（`g2_reference.decide_hold`、`decision['g2']` は G2H と同じ形）。`decision['l2']` は L2 と同じ。

## 手元検査（すべて合格）
| 検査 | ファイル | 内容 |
|---|---|---|
| adapter | `test_agent.py` → `local_checks.json` | 1つの Agent に行を時間順に流す 3,456 系列・17,280 行（12の時系列：境界 10,500m・400m/s・6,000m・300秒、同じ時刻の行、値が有限でない航跡、護衛の特徴を持つ高く速い航跡、3次元の速さ）。独立に書いた引き金と、働く行＝RC の adapter に「L1 を開始から＋G2H 12,000m」、働かない行＝RC の adapter に L2 の旗、を重ねた期待値と全行一致（働いた行 7,776、630秒より前に L1 を評価 5,184・turn が変わった 324、高度保持 972）。旗 off は RC の adapter と完全一致（L2・RCL・PDL・E2L・G2H の旗、1,440 系列）。L2 の提出ZIPの adapter と、旗 off は全行一致（17,280 行）、旗 on は働かない行が一致（9,504 行）。失敗の切り分け 312 行。変異17種（高度・速さ・低い高度・低い数・期限の各2値、護衛も数える、2次元の速さ、引き金を覚えない、L1 を早めない、高度保持をしない、保持 11,000m、守り役以外にも保持）をすべて比較で検出。候補ZIPの旗＝L2の旗＋RAID_GUARD。 |
| Host検査器 | `test_verify.py` → `verify_checks.json` | RC探索の実記録（L2の腕のGブロック、5相手×12試合・40,747 行）。原本は 'L2' として、HG を当てはめた写しは 'HGL' として `verify/hg_verify.py` が受け入れ、改ざん18種を拒否（引き金の時刻・印の反転・早すぎる引き金・g2 の pitch・働かない行の g2・g2 無しの pitch・早い行の守り役・早い行の取り消し・turn だけ戻す・働かない早い行の l1・hg の欠け・invalid・項目の追加・航跡の書き換え・時刻の逆行・ほかの因子の記録・L2 に hg・守り役以外の保持）。hg_reference は独立に書いた引き金と全行で一致。 |

- 見込み（軌跡が変わらないと仮定した写しの値、判定には使わない）：(a) 速攻型の引き金 0.96、(b) 引き金が働いた試合の高度保持の行 86.7 行/試合。(c) の高度は写しでは軌跡が変わらないので低いまま（2295m）で、実際の上昇は先頭jobで確かめる。
- Host 検査器は、L2 の検査器に無い「早い行の守り役の turn の番号（記録した基底で機体基準へ移した方位に最も近い turn 表の番号）」も確かめる（改ざん `early_l1_turn_dropped` を見つけるため。Kaggle 側の s1_check と同じ式）。

## 主張しないこと
- Kaggle上で動くこと（native の互換）・性能は未確認。探索（`../2026-12-09_hg-exploration`）の先頭jobの全回収・Host検査で確かめる。
- 提出の準備はできていない（`candidate_manifest.json` の `submission_ready: false`）。
