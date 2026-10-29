"""実4セルのraw疎通束縛・全消費予約・時計監査の軽量回帰。MLは起動しない。"""
import copy,json,sys,tempfile,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HERE=ROOT/'experiments/2026-10-29_o1-raw-main'
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from common import read,sha
from build import notebook
import launch
from finish import source_clock_helpers
from kaggle_nb.gpu_reservation import assess

PRIOR=ROOT/'experiments/2026-10-29_o1-raw-live-v4'
NATIVE=next((PRIOR/'runs/002_smoke/job01/recovered/files').rglob('native_verification.json'))

class Tests(unittest.TestCase):
    def binding(self,change=None,elapsed=0):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);gate=read(HERE/'smoke_gate.json');ref=read(HERE/'source_reference.json')
            spec=dict(mode='main',lease_seconds=24400,run_name='test_only',gpu_reservation={},smoke_gate=gate,smoke_source_receipt_sha256=sha(NATIVE.parent/'source_receipt.json'))
            notebook('main',p,spec);first=read(p/'notebook.ipynb')['cells'][0]['source'];binding=first[first.index("\nwrite(OUT/'host_gpu_reservation.json'"):]
            def read_fixture(path):
                value=read(path)
                return change(Path(path),value) if change else value
            ns=dict(SPEC=spec,OUT=p,RUNTIME=p,sys=sys,gate=gate,REFERENCE=ref,hits=[NATIVE],read=read_fixture,write=lambda path,value:Path(path).write_text(json.dumps(value)),sha=sha,time=time,START=time.monotonic()-elapsed,snapshot=lambda status:None)
            before=list(sys.path)
            try:exec(compile(binding,'actual_main_cell1_binding','exec'),ns)
            finally:sys.path[:]=before
            return read(p/'smoke_input_binding.json')
    def test_actual_input_binding_accepts_same_source_and_both_reports(self):
        self.assertEqual(self.binding()['status'],'same_source_and_full_raw_smoke_gate_verified')
    def test_actual_input_binding_rejects_tampered_fixed_batch(self):
        def bad(path,value):
            if path.name=='fixed_batch_check.json':value['native']=False
            return value
        with self.assertRaises(AssertionError):self.binding(bad)
    def test_actual_input_binding_rejects_changed_source_and_time_overrun(self):
        def bad(path,value):
            if path.name=='source_receipt.json':value['reference']['archive']['sha256']='f'*64
            return value
        with self.assertRaises(AssertionError):self.binding(bad)
        with self.assertRaises(TimeoutError):self.binding(elapsed=101)
    def test_old_spend_and_inspection_reservation_are_carried(self):
        q=read(PRIOR/'quota_final.json');ledger,r=launch.report(q,'main')
        self.assertTrue(r['permitted']);self.assertAlmostEqual(r['settled_or_reported_spent_seconds'],16892.823)
        self.assertEqual(r['new_lease_seconds'],24400);self.assertEqual(r['future_seconds'],1800)
        self.assertAlmostEqual(r['total_upper_bound_seconds'],43092.823)
        self.assertFalse(r['active_gpu_booking_keys'])
        b=read(HERE/'quota_initial.json')
        r=assess(ledger,b,q,new_lease_seconds=24400,future_seconds=1800,study_cap_seconds=28800)
        self.assertFalse(r['permitted'])
    def test_frozen_clock_rejects_incomplete_drain_and_offclock_updates(self):
        helpers=source_clock_helpers()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);clock=dict(t0=10,deadline=10810);report=dict(optimizer_updates=1,issued_matches=1,completed_matches=1,elapsed_seconds=10801)
            (p/'optimizer_steps.jsonl').write_text(json.dumps(dict(step=1,started=11))+'\n');(p/'rollout_requests.jsonl').write_text(json.dumps(dict(index=0,started=12))+'\n')
            helpers['verify_clock'](p,report,clock)
            bad=dict(report,completed_matches=0)
            with self.assertRaises(ValueError):helpers['verify_clock'](p,bad,clock)
            (p/'optimizer_steps.jsonl').write_text(json.dumps(dict(step=1,started=10810))+'\n')
            with self.assertRaises(ValueError):helpers['verify_clock'](p,report,clock)
    def test_controller_has_only_main_and_no_local_ml(self):
        text=(HERE/'controller.py').read_text();self.assertIn('("main",)',text)
        launch.frozen()
        self.assertFalse(any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules))

if __name__=='__main__':unittest.main()
