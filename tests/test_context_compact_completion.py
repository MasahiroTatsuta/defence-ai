"""Exercise the final artifact path with explicit synthetic inputs, no compute/API/Git."""
from contextlib import ExitStack
from pathlib import Path
import sys,tempfile,unittest,zipfile
from unittest.mock import patch

SCOPE=Path(__file__).resolve().parents[1]/'experiments/2026-11-11_context-compact'
sys.path.insert(0,str(SCOPE))
import finalize_research as f
import comparison_transport as transport


def parent_debit(here,submission):
    parent=here/'parent';parent.mkdir()
    f.save(parent/'final_raw_audit.json',{'synthetic_parent':True})
    f.save(here/'supplemental_budget.json',dict(parent=str(parent),parent_raw_audit_sha256=f.sha(parent/'final_raw_audit.json'),parent_training_and_prior_ZIP_raw_debit_bytes=0))
    f.save(here/'candidate_binding.json',dict(path=str(submission),zip_sha256=f.sha(submission)))


class FinalizationTests(unittest.TestCase):
    def test_preflight_slot_race_preserves_unposted_and_rejects_existing_POST(self):
        with tempfile.TemporaryDirectory() as d,patch.object(transport,'HERE',Path(d)):
            attempt=Path(d)/'comparison_runs/resource_01_01';attempt.mkdir(parents=True)
            (attempt/'notebook.ipynb').write_bytes(b'synthetic frozen notebook')
            transport.preserve_unposted(attempt)
            self.assertFalse(attempt.exists())
            archive=next((Path(d)/'comparison_prepost_failures').iterdir())
            self.assertEqual((archive/'notebook.ipynb').read_bytes(),b'synthetic frozen notebook')
            lock=attempt/'job01/post_once.lock';lock.parent.mkdir(parents=True);lock.write_text('synthetic acceptance unknown')
            with self.assertRaisesRegex(AssertionError,'already submitted'):transport.preserve_unposted(attempt)
            self.assertTrue(lock.exists())

    def test_result_review_raw_audit_and_retry_after_push_failure(self):
        with tempfile.TemporaryDirectory() as d,ExitStack() as stack:
            root=Path(d);here=root/'experiments/test';here.mkdir(parents=True)
            stack.enter_context(patch.object(f,'ROOT',root));stack.enter_context(patch.object(f,'HERE',here))
            stack.enter_context(patch.object(f,'diagnostic_report',return_value={'rows':[]}))
            sync=stack.enter_context(patch.object(f,'sync_github',side_effect=[RuntimeError('synthetic push failure'),None]))
            (root/'docs').mkdir();(root/'docs/HANDOFF.md').write_text('previous handoff')
            (root/'docs/decision_log.md').write_text('previous decisions')
            (here/'artifacts').mkdir();submission=root/'submission.zip'
            with zipfile.ZipFile(submission,'w') as z:z.writestr('__init__.py','# fixture')
            f.save(here/'final_artifact.json',dict(status='selected_actual_ZIP7_passed_exported',paths=[str(submission)],zip_sha256=f.sha(submission),selected='R0'))
            parent_debit(here,submission)
            for name in ('bootstrap_runs','bootstrap_failures','native_runs','gpu_runs','gpu_failures','semantic_run','semantic_failures','comparison_runs'):
                arc=here/name/'attempt/job01/recovered';arc.mkdir(parents=True)
                (arc.parent/'post_once.lock').write_text('synthetic POST')
                (arc/'original.txt').write_text('synthetic original '+name)
                f.save(arc/'inventory.json',{'original.txt':{'sha256':f.sha(arc/'original.txt'),'bytes':(arc/'original.txt').stat().st_size}})
            out=here/'main_output';out.mkdir()
            f.save(out/'checkpoint_verification.json',{'selected_checkpoint':{'optimizer_updates':1234}})
            f.save(here/'gpu_main_gate.json',dict(output_root=str(out),completed_matches=16,reported_epoch_GPU_seconds='5000'))
            f.save(here/'budget.json',dict(GPU_carried_seconds='64219.225',total_reserved_bytes=16*1024**3,new_components_bytes={'training_all_raw':256*1024**2}))
            f.save(here/'resource_completion.json',{'matches':20});f.save(here/'selected_ZIP_completion.json',{'matches':7})
            f.save(here/'comparison_reforecast.json',dict(performance_launch_ready=False,gates={'deadline':False}))
            with self.assertRaisesRegex(RuntimeError,'synthetic push failure'):f.finish()
            manifest=f.read(here/'final_review_manifest.json');review=Path(manifest['path']);pin=f.sha(review)
            self.assertEqual(f.read(here/'final_raw_audit.json')['raw_files'],8)
            text=(here/'result.md').read_text();self.assertIn('性能比較は起動していない',text);self.assertIn('R0',text)
            with zipfile.ZipFile(review) as z:
                self.assertEqual(z.read('submission/submission.zip'),submission.read_bytes());self.assertIsNone(z.testzip())
            f.finish();self.assertEqual(sync.call_count,2);self.assertEqual(f.sha(review),pin)
            self.assertEqual((here/'result.md').read_text(),text)
            submission.write_bytes(b'changed')
            with self.assertRaises(AssertionError):f.finish()

    def test_started_unrecovered_version_blocks_completion(self):
        with tempfile.TemporaryDirectory() as d,ExitStack() as stack:
            here=Path(d);stack.enter_context(patch.object(f,'HERE',here))
            submission=here/'submission.zip';submission.write_bytes(b'fixture')
            f.save(here/'final_artifact.json',dict(status='selected_actual_ZIP7_passed_exported',paths=[str(submission)],zip_sha256=f.sha(submission),selected='R0'))
            parent_debit(here,submission)
            lock=here/'gpu_failures/failed/job01/post_once.lock';lock.parent.mkdir(parents=True);lock.write_text('fixture')
            with self.assertRaisesRegex(AssertionError,'unrecovered started version'):f.finish()


if __name__=='__main__':unittest.main()
