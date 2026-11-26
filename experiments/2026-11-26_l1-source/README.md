# L1（自軍護衛の前方に1機を留める）の実装と手元検査（2026-11-26、POST前）

[設計](../2026-11-25_l1-design/design.md) 1章の規則の実装。Q1の実装（`experiments/2026-11-24_q1-source`、Q1の提出用ZIPと同一bytes）に1因子を足した。

- `helpers/l1_reference.py`：純粋な判定（stdlibのみ）。守りの位置 S＝自軍護衛＋(40km,0)（自チーム座標）。弾のある支援機（突破役でない、ammo≥1）のうち S に水平距離で最も近い1機（同じ距離なら名前の順）が守り役。守り役が S から15kmより離れていて（ちょうど15kmは戻さない）、D2の担当でなく、自機MWSが False なら、自機から S への水平方位を返す。相手の航跡は使わない。
- `helpers/s1_adapter.py`：Q1の後・N1の前に `_guard_station` を足した。方位から機体基準への変換と turn 表の選択はP1（`_engage`）と同じ。target・pitch・射撃設定は変えない。旗 `GUARD_STATION`（s1_armに無ければ false＝Q1のadapterと同じ）。記録は `decision['l1']=dict(applied, guard, station, distance, armed_supports, bearing, reason, nn_turn, applied_turn[, body_relative_bearing])`、適用時は `decision['applied_turn']` も更新。
- `package.py` → `L1_candidate.zip`（SHA 289ece1e…7aa7、4,018,853bytes、23 members、Git対象外）。旗はQ1の提出用ZIPと同じ＋`GUARD_STATION=True`。Q1の提出用ZIP（SHA 5a4cd865…00a1）と違うのは `s1_adapter.py`・`s1_arm.py`・`l1_reference.py`（追加）だけ（`candidate_manifest.json`）。
- `test_agent.py` → `local_checks.json`（合格、`test_agent.log`）：
  - 実R0のdeploy全体（stdlibの境界stub）で、元のQ1 adapter（Q1 sourceの実bytes）の行動に、検査内で独立に書いたL1の規則（独立に計算した守り役と方位、機体の向きを引いた角に最も近い turn）を重ねた期待値と照合。土台の旗2通り×16,632通り。差し替え588件（turnが変わったもの428件はすべてdeployの出力まで届く）、ひもの内側516・D2担当の守り役480・MWS中の守り役1,584・守り役でない10,296、Q1のtarget差し替えと同時の差し替え150。配置6種（守り役が15kmちょうど、同じ距離で名前の順、護衛が動く、守り役が後方、味方の弾0で守り役が入れ替わる）。
  - 変異10種（守りの位置20km・60km、ひも0・35km、最も遠い機体、D2担当を無視、MWSを無視、突破役にも適用、弾0の支援機も候補、護衛へ向ける）はすべて検出。
  - 旗offでQ1 adapterと9,504通り一致、l1の記録も付かない。判定の例外・合法snapshotなしで何も変えない。単体検査21項目。
- native互換性・性能は未確認（探索の先頭jobで確かめる）。
