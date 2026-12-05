# RC（低い相手戦闘機へは RNorm .3 以下まで撃たない）の実装と手元検査

設計・判定式：[design.md](../2026-12-06_rc-design/design.md)・[judge.py](../2026-12-06_rc-design/judge.py)（SHA `2343d8f2…be78`）。根拠：[design.md 1章](../2026-12-06_rc-design/design.md)・[evidence/](../2026-12-06_rc-design/evidence/)。新しい対戦0、POST0。

## 候補ZIP

- **RCL**＝L2（公開の①、提出ZIP SHA 42157d50…97bc4）＋RC：`RCL_candidate.zip`（Git対象外）、SHA `aea4151811fd3a76760ed8e0d2bd6052ca20ff3f78645c5a7153ad4cfc7c2d9d`、4,044,421 bytes。`package.py` が作る（`candidate_manifest.json`）。
- L2の提出ZIPとの差：`s1_adapter.py`・`s1_arm.py`（`SHOT_RANGE_CAP = True` と説明1文を足しただけ）と、参照の追加（e1・ev1・evf・g2・pd・q2・s3・t1 の `*_reference.py`〈PDLの候補ZIPと同じbytes〉と新しい `rc_reference.py`）。Agent本体（`R8ContestPyAgentSample01.py`）・重み（`model.pth`）・設定は L2 と同じbytes。
- adapter は PDL の候補ZIP（SHA dde77467…a361）の adapter に RC の段を足したもの（消した行は docstring の閉じ1行だけ）。RC 以外の旗（E1〜PD）は L2 と同じく無効（getattr の既定 off）。

## RC の規則（`helpers/rc_reference.py`、adapter の最後の段）

- 対象：どの戦闘機も（突破役・支援機・守り役）。ほかのすべての規則の後の target が航跡を指し（0でない、航跡一覧の範囲内）、その航跡が相手護衛と識別されず（`s1_reference.is_escort_track`）、高度（自チーム座標の −z）が 8,000m 未満（ちょうど8,000mは当てない）で、NN の選んだ射撃閾値が .3 より大きい（.4・.5）行。
- その行の射撃閾値の番号を、`shotThresholdTable` の .3 の番号（3）にする。target・turn・pitch・射撃間隔は変えない。
- 入力は最後の target 行動・NN の射撃閾値・観測した航跡（`lastTrackInfo`、ほかの規則と同じ合法の航跡）・`maxEnemyNum`・`shotThresholdTable` だけ。表に .3 が1つだけ無い・値が有限でない・閾値が表の外・`use_Rmax_fire` が無効・合法の入力が無い、のときは `invalid` などとして射撃閾値を変えない。

## 手元検査（すべて合格）

| 検査 | ファイル | 内容 |
|---|---|---|
| adapter の総当たり・変異・旗off | `test_agent.py` → `local_checks.json` | 82,080通り（土台の旗の組 L2・E2L・EVL・PDL）で独立に書いた RC と一致（当たった 7,780、ほかの規則で target が変わった行で当たった 2,300）。実R0の deploy 9,720通りで、出力が変わるのは標的の RNorm が (.3, もとの閾値] の408件だけ（当たっても効かない816件）。変異10種（上限 .2・.4、高度 7,000m・9,000m、8,000m を含める、護衛にも当てる、閾値0、NN の target で判断、射撃間隔も変える、ずれた座標の高度）を検出。旗offで PD の adapter と7,296通り一致。参照の単体36項目。失敗の切り離し5種。import は stdlib（math）と PD の遅れた native だけ。 |
| L2の提出ZIPとの一致 | `test_l2_base.py` → `l2_base_checks.json` | 56,832通りで、旗off は L2 の提出ZIPの adapter と完全一致（rc の記録なし）、旗on は L2＋独立に書いた RC と一致（当たった 8,008）。実R0の deploy（L2 と RCL の Agent は同じbytes）10,260通りで、RC が当たらない行は出力が一致し、当たる行は L2 の deploy に RC の閾値を渡したものと一致（出力が変わったのは351件、すべて RNorm が (.3, もとの閾値] の行）。候補ZIPの旗・bytes。 |
| Host検査器 | `test_verify.py` → `verify_checks.json` | EVL探索の実記録（L2の腕のGブロック80試合・50,543行）へ RC を当てはめた写しを `verify/rc_verify.py` が受け入れ、改ざん18種を拒否。実記録の発射836発すべてで「標的の RNorm（同じ行の NN の入力 friend_enemy_relative）≤ 適用した閾値」が成り立つ（NN の入力と deploy の行の突き合わせの確認）。RCが当たる行の見込みは 22.4行/試合（相手ごとに 4.9〜39.3）、RC があれば撃たなかった実際の発射は 197発（2.5発/試合）。検査器の NN の入力の読み方（`nn_own_rnorms`）が、この検査の別に書いた読み方と全行で同じ値。 |

## 主張しないこと

- Kaggle上で動くこと（native の互換）・性能は未確認。探索（`../2026-12-06_rc-exploration`）の先頭jobの全回収・Host検査で確かめる。
- 提出の準備はできていない（`candidate_manifest.json` の `submission_ready: false`）。通った場合だけ、実ZIP7を別に行う。
