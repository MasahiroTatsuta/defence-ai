"""再開時は同じ独立検査票を認め、別内容での上書きを拒否する。"""
import json,tempfile
from pathlib import Path
import run_gates
from run_gates import save_verified
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'gate.json';save_verified(p,{'status':'passed','sha':'a'});original=p.read_bytes()
 save_verified(p,{'status':'passed','sha':'a'});assert p.read_bytes()==original
 try:save_verified(p,{'status':'passed','sha':'b'});raise AssertionError('different gate accepted')
 except ValueError:pass
with tempfile.TemporaryDirectory() as d:
 root=Path(d);run_gates.H=root/'release';run_gates.H.mkdir();live=root/'2026-11-02_pmix-live-backend';live.mkdir();plan=root/'all.json';plan.write_text('{}')
 base=live/'release.json';base.write_text(json.dumps({'schema':'pmix-release-v1','launch_ready':True,'source_archive_sha256':'source'}))
 rp=live/'route_pair_plan.json';rp.write_text('{}');settle=live/'independent_verification.json';settle.write_text('{}')
 route=live/'route_release.json';route.write_text(json.dumps({'schema':'pmix-route-release-v1','launch_ready':True,'initial_release_sha256':run_gates.sha(base),'route_pair_plan_sha256':run_gates.sha(rp),'initial_settlement_sha256':run_gates.sha(settle),'all_gate_plan_sha256':run_gates.sha(plan),'source_archive_sha256':'source'}))
 assert run_gates.checked_release('all',plan)[1]['launch_ready']
 base.write_text('{}')
 try:run_gates.checked_release('all',plan);raise AssertionError('changed initial release accepted')
 except ValueError:pass
print('gate resume: identical result accepted, changed result rejected')
