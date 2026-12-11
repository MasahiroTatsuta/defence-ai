# LCR の候補ZIP（LC＋HG＋HR、2026-12-11）

[設計](../2026-12-11_lcr-design/design.md)の規則 HR を、LCH の候補ZIP（[lch-source](../2026-12-10_lch-source/README.md)、LC＋HG）に足した。新しい対戦0・投稿0。

- `LCR_candidate.zip`（SHA 9f3a7b08392c…、4,050,587 bytes）。`package.py` が LCH の候補ZIPから作る。LCH との違いは `s1_adapter.py`・`s1_arm.py`・新しい `hr_reference.py` だけ。
  重み・Agent本体・ほかの helper は LC と同じbytes（`candidate_manifest.json`）。腕の定数は LCH＋`RAID_STRIKER = True`・`RAID_STRIKER_DEADLINE_S = 240.0`。
- `helpers/hr_reference.py`：gate（HG の引き金が240秒以内）と、相手護衛を狙う距離の上限（gate かつ高度10,000m以上なら60km、ほかは30km）の純粋な判定。
- `helpers/s1_adapter.py`：HG の引き金を E1/E2 の前へ移して gate を決め（`RAID_STRIKER` のときだけ）、E2 の上限に HR(b)、PD の後に HR(a)（`s3_reference.decide_hold` で突破役の高度12,000m保持）を当てる。
  `RAID_STRIKER` が無い腕（LCH・LC）では LCH と同じ動き。

## 手元検査（どれも合格）

- `test_agent.py` → `local_checks.json`：HG の検査の仕組み（LCH の test_agent）で、LCR の adapter の出力を、この検査の中で独立に書いた HR の期待値と照合（43,776行、gate 15,552行、
  高度保持1,944行、相手護衛の航跡を残した行132）。フラグを外すと LCH・LC と同じ出力（1,024列）。変異12種（期限230/250秒、高度9,000/11,000m、距離50/70km、全員に保持、保持なし、
  11,000m保持、常に gate、距離の規則なし、遅い引き金）をすべて検出。
- `test_verify.py` → `verify_checks.json`：`verify/lcr_verify.py`（RC → PD → HR → E2 → HG → L2）が、LCH探索の LCH の実記録60試合（各相手12）に HR を独立に当てはめた写しを受け入れ、
  数が当てはめと一致（45,546行、gate 10,508行、保持2,800行）。改ざん13種（gate の反転・期限・gate でない60km・高度・保持の機体・pitch・保持を消す・NN の pitch・gate の外の保持・
  記録を消す・腕の取り違え2種）をすべて拒否。相手護衛の航跡を残す行（実記録の写しには無い）は合成の行で確かめた（受け入れ1・拒否6）。
- 写しの軌跡は LCH の記録のまま（HR(a) で突破役が実際に上がることは写しでは起きない）。性能の見込みではない。

`verify/` の検査器は探索の実行dirの `helpers/` と同じbytes（探索の `test_projection` が照合する）。
