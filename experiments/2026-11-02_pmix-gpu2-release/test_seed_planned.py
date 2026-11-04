"""実seed予約を保ったまま、凍結計画とその改変拒否を確認。"""
import tempfile
from pathlib import Path
import reserve_seed
with tempfile.TemporaryDirectory(prefix='test_seed_plan_',dir=reserve_seed.LIVE) as d:
 p=Path(d)/'spec.json';p.write_text('{"mode":"synthetic"}\n')
 name=str(p.resolve().relative_to(reserve_seed.ROOT.resolve()));pins={name:reserve_seed.sha(p)}
 assert reserve_seed.validate(planned_files=pins)['status']=='candidate_reaudited_not_reserved'
 p.write_text('{"mode":"changed"}\n')
 try:reserve_seed.validate(planned_files=pins);raise AssertionError('altered plan accepted')
 except reserve_seed.ReservationError:pass
print('seed reservation: pinned planned spec accepted; altered spec rejected')
