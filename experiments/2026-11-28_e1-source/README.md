# E1（相手護衛への遠距離射撃の禁止）の実装と手元検査（2026-11-28、POST前）

[設計](../2026-11-28_e1-design/design.md) 1章の規則の実装。L2の実装（`experiments/2026-11-27_l2-source`、L2の提出用ZIPと同一bytes）に1因子を足した。

- `helpers/e1_reference.py`：純粋な判定（mathのみ）。S1の役割がある行で、土台の後の target が相手護衛と識別できる航跡を指し、自機からその航跡までの3次元距離が40,000mを越えるなら target を0にする（ちょうど40kmは撃てる）。突破役・支援機の両方。
- `helpers/s1_adapter.py`：Q1の後・L1/L2の前に `_escort_range` を足した（Q1の `_support_closing` と同じ形、targetだけ）。旗 `ESCORT_RANGE_HOLD`（s1_armに無ければ false＝L2のadapterと同じ）。記録は `decision['e1']=dict(applied, nn_target, applied_target, range, escort_track, reason)`。
- `package.py` → `E1_candidate.zip`（SHA 701a6ac9…31e0、4,021,770bytes、25 members、Git対象外）。旗はL2の提出用ZIPと同じ＋`ESCORT_RANGE_HOLD=True`。L2の提出用ZIP（SHA 42157d50…97bc4）と違うのは `s1_adapter.py`・`s1_arm.py`・`e1_reference.py`（追加）だけ（`candidate_manifest.json`）。
- `test_agent.py` → `local_checks.json`（`test_agent.log`、合格：42,240通りで一致、差し替え6,656件〈突破役1,664・支援機4,992〉、ちょうど40kmの境界32件、旗offでL2と5,280通り一致、単体15項目）：L2 adapter（L2 sourceの実bytes）の行動・判断に、検査内で独立に書いたE1の規則を重ねた期待値と、境界stubの全組み合わせ（配置6・機体4・自機MWS2・場面14・高度2・残弾2・target全通り・時刻0/630秒・土台の旗2通り）で照合。距離の違う相手護衛の航跡（ちょうど40km・35km前後・遠方）を足した。実R0のdeployに通しても一致し、差し替えが出力まで届く。変異6種（35km・45km・水平距離・護衛以外にも適用・ちょうど40kmも禁止・突破役を除外）を検出。旗offでL2 adapterと一致、例外時・合法snapshotなしで何も変えない。
- native互換性・性能は未確認（探索の先頭jobで確かめる）。
