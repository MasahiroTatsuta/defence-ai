# L2（L1の守りを試合の時刻630秒以降だけ使う）の実装と手元検査（2026-11-27、POST前）

[設計](../2026-11-26_l2-design/design.md) 1章の規則の実装。L1の実装（`experiments/2026-11-26_l1-source`）に、時刻の条件1つを足した。

- `helpers/l2_reference.py`：純粋な判定（mathのみ）。`before_switch(t, switch_time)` は試合の経過時刻 t が切り替え時刻より前なら True（ちょうど630秒から働く）。`keep()` は切り替え前の記録（`l1_reference.decide` の戻り値と同じ形、reason='before the switch time'）。相手の航跡も味方の位置も読まない。
- `helpers/l1_reference.py`：L1の候補ZIPと同一bytes（変えていない）。
- `helpers/s1_adapter.py`：L1の `_guard_station` で、旗 `GUARD_AFTER_S` が与えられていて `before_switch` なら `keep()`、そうでなければ従来どおり `l1.decide`。時刻は合法snapshotの経過時刻（`manager.getElapsedTime()`）。`decision['l2']=dict(switch_time=630.0, active=t>=630)` を記録する。旗が無い・NoneならL1のadapterと同じ。
- `helpers/s1_arm.py`・`package.py` → `L2_candidate.zip`（SHA baaa58f0…f12b、4,020,083bytes、24 members、Git対象外）。旗はL1と同じ＋`GUARD_AFTER_S=630.0`。Q1の提出用ZIP（SHA 5a4cd865…00a1）と違うのは `s1_adapter.py`・`s1_arm.py`・`l1_reference.py`・`l2_reference.py`（後ろ2つは追加）だけ（`candidate_manifest.json`）。
- `test_agent.py` → `local_checks.json`（`test_agent.log`）：
  - 期待値は実物2つ：試合の経過時刻が630秒より前は **Q1 adapter**（Q1 sourceの実bytes）、630秒以降は **L1 adapter**（L1 sourceの実bytes。L1の守りの規則そのものはL1の検査で独立に照合済み）の行動・判断。判断の記録は l1（切り替え前）と l2 が足されるだけ。
  - 境界stubの全組み合わせ（配置6・機体4・自機MWS2・場面11・高度2・残弾3・味方の弾0の有無2・turn3）×時刻8（0・3・627・629.999・630・630.001・633・900秒）×土台の旗2通り。
  - 実R0のdeployに通しても一致し、630秒以降の差し替えが出力まで届く。
  - 時刻の条件の変異6種（627秒・633秒・条件なし・条件の逆・630秒ちょうどを含めない・常に切り替え前）はすべて検出。
  - 旗 `GUARD_AFTER_S=None` でL1 adapterと、`GUARD_STATION=False` でQ1 adapterと完全一致（l2の記録も付かない）。
  - 時刻の判定が例外でも土台の行動のまま、合法snapshotが作れないときも何も変えない。stdlibのみ、相手の真値を読まない。
- native互換性・性能は未確認（探索の先頭jobで確かめる）。
