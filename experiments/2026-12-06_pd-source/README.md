# PD（撃った支援機は15秒間、目標に背を向ける）の実装と手元検査

設計・判定式：[design.md](../2026-12-06_pd-design/design.md)・[judge.py](../2026-12-06_pd-design/judge.py)（SHA `3efb8c24…89ce`）。根拠：[誘導状態の調査](../2026-12-05_guidance-mining/result.md)。新しい対戦0、POST0。

## 候補ZIP

- **PDL**＝L2（公開の①、提出ZIP SHA 42157d50…97bc4）＋PD：`PDL_candidate.zip`（Git対象外）、SHA `dde774677856bf243e54bf26d854cb457f9ce7b2392d4915d359002a40f1a361`、4,042,115 bytes。`package.py` が作る（`candidate_manifest.json`）。
- L2の提出ZIPとの差：`s1_adapter.py`・`s1_arm.py`（`POST_LAUNCH_DRAG=True` を足しただけ）と、参照の追加（e1・ev1・evf・g2・pd・q2・s3・t1 の `*_reference.py`）。Agent本体（`R8ContestPyAgentSample01.py`）・重み（`model.pth`）は L2 と同じbytes。
- adapter は EVF の候補ZIP（SHA 677c7990…9c89）の adapter に PD の段を足したもの（消した行は docstring の閉じだけ）。ほかの参照は EVF の候補ZIPの member と同じbytes。PD 以外の旗（E1〜EVF）は L2 と同じく無効。

## PD の規則（`helpers/pd_reference.py`、adapter の L2 の段の後）

- 対象：S1の突破役でない支援機で、自機MWSが無く、ほかの規則（S1・P1/D2・L1/L2）がこの行の turn を変えていない行。
- 自機の生きている発射済みの誘導弾のうち、飛翔時間が15秒以下（`WINDOW_S`、15秒ちょうどを含む）のものがあれば、最新の弾の推定目標から真後ろへ離れる向き（自チーム座標）へ turn を変える。turn 表の最も近い値（同点は NN の turn を残し、なければ小さい番号）。
- 自機の弾の値は R0 の NN の入力 friend_missile と同じ作り方：飛翔時間＝いまの時刻−発射時刻、推定目標＝弾の目標の航跡を自機の座標へ移して現在時刻へ外挿した位置（`ASRCAISim1.core` の Time・Track3D、PD が有効なときだけ遅れて import）。
- 値が読めない・有限でないときは `invalid` として turn を変えない。変えるのは turn だけ（target・pitch・射撃の設定は変えない）。

## 手元検査（すべて合格）

| 検査 | ファイル | 内容 |
|---|---|---|
| adapter の総当たり・変異・旗off | `test_agent.py` → `local_checks.json` | 82,944通りで独立に書いた PD と一致（当たった 12,240・turn が変わった 9,296）。実R0の deploy 432通りで、変わった198件がすべて出力へ届く。変異12種を検出。旗offで EVF の adapter と4,608通り（土台の旗の組ごと）一致し、返す行動・判断・EVF の記録が同じで pd の記録も付かない。参照の単体25項目。Time・Track3D の失敗・欠け・NaN・絶対座標の行動は `invalid` として turn を残す。import は stdlib（math）と遅れた native だけ。 |
| L2の提出ZIPとの一致 | `test_l2_base.py` → `l2_base_checks.json` | 59,136通りで、旗off は L2 の提出ZIPの adapter と完全一致（PD の記録なし）、旗on は L2＋独立に書いた PD と一致（当たった 8,496・変わった 8,320）。実R0の deploy で変わった92件がすべて出力へ届く。 |
| Host検査器 | `test_verify.py` → `verify_checks.json` | EVL探索の実記録（L2の腕のGブロック60試合・36,872行）へ PD を当てはめた写しを `verify/pd_verify.py` が受け入れ、改ざん13種を拒否。全行で、記録した自機の弾が同じ行の NN の入力 friend_missile と一致（8,468発）。PDが当たった行の見込みは 10.85行/試合（相手ごとに 7.6〜16.7）。検査器の NN の入力の読み方（`nn_friend_missiles`）が、この検査の別に書いた読み方と全行で同じ値。 |
| 残弾と発射済みの数 | `test_ammo.py` → `ammo_checks.json` | 検査器の「発射済み＝搭載−残弾」が deploy の行で成り立つか：EVL探索のGブロックのL2の全300試合・57,904区間で、陣営の残弾の減りと NN の入力で見えた発射の数が 57,903区間で一致。ちょうど次の deploy の時刻に撃った725発は、どれも前の区間に数えられていない（1刻みのずれは無い）。1区間だけ、撃ってすぐ消えた弾で減りが多い（ずれではない）。 |

## 主張しないこと

- Kaggle上で動くこと（native の互換）・性能は未確認。探索（`../2026-12-06_pd-exploration`）の先頭jobの全回収・Host検査で確かめる。
- 提出の準備はできていない（`candidate_manifest.json` の `submission_ready: false`）。通った場合だけ、実ZIP7を別に行う。
