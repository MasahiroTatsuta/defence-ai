# S3（高く速い突破役）の実装と手元検査（2026-12-01、POST前）

[設計](../2026-12-01_s3-design/design.md) 1章の規則の実装。Q2の実装（`experiments/2026-11-30_q2-source`、Q2の提出用ZIPと同じmembers）に、ひとつの規則「高く飛び、高さに見合った距離で撃つ」の(a)(b)を足した。

- `helpers/s3_reference.py`：純粋な判定（mathのみ）。
  - (a) `decide_hold`：S1の突破役で、S1が介入している行（mode が STRIKE か SEARCH）だけ、pitch を高度12,000m保持の指令（e＝12,000−高度：＞1,500m→+10°、＞250m→+5°、|e|≤250m→0°、≥−1,500m→−5°、それ未満→−10°）の `pitchTable` の番号にする。一意に無い・高度が非有限なら変えない。指令と番号はS2（`2026-11-16_s2-source` の `s2_reference`、12km腕）と同じ（検査で区切りの両側と乱数の高度3,000点余りの一致を確認）。
  - (b) `escort_range_limit`・`decide_escort`：相手護衛への距離の上限を自機の高度で決める（10,000m以上なら60km、未満は40km）。判定の形は `e1_reference.decide` と同じで、上限だけを引数で受け取る（`e1_reference.py` のbytesは変えない。上限40kmではE1と、乱数の入力3,000件で完全一致）。
- `helpers/s1_adapter.py`：
  - E1の段で、旗 `ESCORT_RANGE_BY_ALTITUDE` が真なら、上限を (b) で決める。`decision['e1']` に `altitude`・`limit` を足す。
  - L1/L2の後（N1の前）に `_striker_hold` を足した（pitchだけ）。旗 `STRIKER_HOLD_ALTITUDE_M`（`s3_reference.HOLD_ALTITUDE_M` と一致しなければ評価の失敗として何も変えない）。記録は `decision['s3']=dict(applied, nn_pitch, applied_pitch, altitude, command_deg, reason)`。
  - どちらの旗も無い・偽／None なら、Q2のadapterと同じ行動・判断を返す。評価に失敗したら直前の行動を保ち、reason='invalid: …' を記録する。
- `package.py` → `S3_candidate.zip`（SHA 2672bacae8b6…f966、4,026,971bytes、27 members、Git対象外）。旗はQ2の提出用ZIPと同じ＋`ESCORT_RANGE_BY_ALTITUDE=True`・`STRIKER_HOLD_ALTITUDE_M=12000.0`。Q2の提出用ZIP（SHA adb786d8…1c36、Q2実ZIP7合格）と違うのは `s1_adapter.py`・`s1_arm.py`・`s3_reference.py`（追加）だけ（`candidate_manifest.json`）。
- `test_agent.py` → `local_checks.json`（合格）：結果は下の「手元検査」。
- native互換性・性能は未確認（探索の先頭jobで確かめる）。

## 手元検査（`test_agent.py`）
（結果は `local_checks.json` を正本とし、下に要約を書く）
