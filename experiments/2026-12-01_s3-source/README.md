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

## 手元検査（`test_agent.py` → `local_checks.json`、合格）
Q2 adapter（Q2 sourceの実bytes）の行動・判断に、検査内で独立に書いたS3の規則（(b) 高度で決めた上限で護衛の航跡への target を残す／0にする、(a) 介入中の突破役の pitch を保持の指令へ）を重ねた期待値と照合した。
- 全組み合わせ（配置6・機体4・自機MWS2・場面17・自機の高度7〈配置どおり10,000m、2,000、9,999.5、10,500、11,750、12,800、14,000〉・残弾2・target全通り・時刻0/630秒）：**95,424通りで一致**。
  - (b)：護衛の航跡を狙う行14,896のうち、高いので40km超でも残した行1,000（うち支援機320）、ちょうど60km・ちょうど40kmの境界 各16。
  - (a)：差し替え11,928（すべて突破役・自機MWS中0・支援機0）、指令の5つすべて（+10°・+5°・0°・−5°・−10°）が出た。MWS中の突破役（S1が介入しない）11,928行は変えない。
  - N1の旗をonにした検査（高度3つ、40,896通り）でも一致（N1は(a)の後で突破役に掛からない）。
- 実R0のdeployに通しても一致（936通り）。差し替え172件（target 24・pitch 156）がすべて出力まで届く。
- 変異19種をすべて検出：(a) 保持高度11,000m／13,000m、区切り500m／1,000m、角度10/15°、支援機に当てる、介入の有無によらず全機に当てる、S1が介入しない行にも当てる、自機MWS中にも当てる。(b) 高度の区切り9,000m／11,000m、ちょうど10,000mを低い側にする、上限50km／70km、低い側の上限50km、ちょうど上限も撃たない、水平距離、高度を無視（E1の40km）、支援機には40kmのまま。
- 旗：両方off でQ2 adapterと6,816通り完全一致（s3の記録も e1 の altitude・limit も付かない）、(b)だけ・(a)だけでもう片方は何も変えない（各6,816通り）。
- 失敗の切り分け：(a)・(b)の判定の例外、arm の保持高度の不一致、合法snapshotなしで、直前の行動のまま返し、reason='invalid: …'／'no legal snapshot' を記録。
- 単体54項目（上限40kmのE1との乱数3,000件の完全一致、S2の指令・番号との一致、境界、不正入力の拒否など）。s1/p1/w1/d2/n1/w2/q1/l1/l2/e1/q2_reference はQ2とbytes一致、提出モジュールのimportは math だけ、航跡の真値は参照しない。
- 検査の途中で直したのは検査側だけ：(1) 支援機ではQ2の記録の理由が 'not a striker'、(2) N1の旗をonにした検査で、(a)の記録の nn_pitch とN1の記録は(a)の前・後の値になる、(3) 変異「全機に当てる」が介入の条件つきだと本来の規則と同じなので「介入の有無によらず全機」に替えた、(4) 単体検査の pitch 番号が表の外、(5) 変異の検査は時刻0・残弾4に絞り、(a)の区切りの内側（差400m）を足した高度で回す。実装は変えていない。
