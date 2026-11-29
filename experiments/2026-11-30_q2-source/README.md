# Q2（突破役の接近速度の射撃規律）の実装と手元検査（2026-11-30、POST前）

[設計](../2026-11-30_q2-design/design.md) 1章の規則の実装。E1の実装（`experiments/2026-11-28_e1-source`、E1の提出用ZIPと同じmembers）に1因子を足した。

- `helpers/q2_reference.py`：純粋な判定（mathのみ）。S1の突破役の行で、土台の後の target が相手護衛と識別できない航跡を指し、その接近速度が300m/s未満なら target を0にする（ちょうど300m/sは撃てる）。接近速度の式はQ1（`q1_reference.closing_speed`）と同じ（検査でランダム2,000組の一致を確認）。
- `helpers/s1_adapter.py`：E1の後・L1/L2の前に `_striker_closing` を足した（Q1の `_support_closing` と同じ形、targetだけ）。旗 `STRIKER_CLOSING_DISCIPLINE`（s1_armに無ければ false＝E1のadapterと同じ）。記録は `decision['q2']=dict(applied, nn_target, applied_target, closing, escort_track, reason)`。
- `package.py` → `Q2_candidate.zip`（SHA abca4d29…9f40、4,023,731bytes、26 members、Git対象外）。旗はE1の提出用ZIPと同じ＋`STRIKER_CLOSING_DISCIPLINE=True`。E1の提出用ZIP（SHA e1dc7aa3…2c9c）と違うのは `s1_adapter.py`・`s1_arm.py`・`q2_reference.py`（追加）だけ（`candidate_manifest.json`）。
- `test_agent.py` → `local_checks.json`（`test_agent.log`、合格）：E1 adapter（E1 sourceの実bytes）の行動・判断に、検査内で独立に書いたQ2の規則を重ねた期待値と、境界stubの全組み合わせ（配置6・機体4・自機MWS2・場面17・高度2・残弾2・target全通り・時刻0/630秒・N1の旗2通り）で照合：27,264通り×2で一致、差し替え1,636件（すべて突破役、離れていく航跡904、自機MWS中818）、ちょうど300m/sの境界40件、支援機への差し替え0。実R0のdeployに通しても一致し、差し替え50件がすべて出力まで届く。変異7種（250m/s・350m/s・水平の接近速度・護衛も対象・ちょうど300m/sも禁止・自機の速度を無視・支援機に当てる）をすべて検出。旗offでE1 adapterと6,816通り一致、例外時・合法snapshotなしで何も変えない。単体21項目。
  - 検査の途中で直したのは検査側だけ：(1) 独立の期待値に target の上限（maxEnemyNum=5）を入れ忘れていた、(2) 検査用の航跡3つが配置の自機と同じ位置にあった（距離0）、(3) 単体検査の期待値の符号。実装は変えていない。
- native互換性・性能は未確認（探索の先頭jobで確かめる）。
