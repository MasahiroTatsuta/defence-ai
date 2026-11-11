"""No network/native imports: protect POST ambiguity, immutable conditions and retry priority."""
from contextlib import ExitStack
from datetime import datetime, timezone, timedelta
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

SCOPE=Path(__file__).resolve().parents[1]/'experiments/2026-11-11_context-residual'
sys.path.insert(0,str(SCOPE))
import bootstrap_control as c


class BootstrapTests(unittest.TestCase):
    def test_frozen_conditions_prevent_network(self):
        with tempfile.TemporaryDirectory() as d, patch.object(c,'HERE',Path(d)):
            root=Path(d)
            c.save(root/'budget.json',{'changed':True})
            c.save(root/'bootstrap_release.json',{'code_sha256':{},'data_sha256':{'budget.json':'wrong'}})
            with patch.object(c,'token',side_effect=AssertionError('network must not be touched')) as token:
                with self.assertRaisesRegex(AssertionError,'frozen conditions changed'):c.post(1)
                token.assert_not_called()

    def test_terminal_and_actual_saved_progress_suppress_retry(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d);now=datetime.now(timezone.utc)
            c.save(a/'job01/execution.json',{'started_utc':(now-timedelta(seconds=301)).isoformat()})
            self.assertTrue(c.wants_retry(a,{'status':'running'},now))
            self.assertFalse(c.wants_retry(a,{'status':'complete'},now))
            c.save(a/'live/state.json',{'last_contact_utc':now.isoformat()})
            self.assertTrue(c.wants_retry(a,{'status':'running'},now))
            c.save(a/'live/state.json',{'last_event_utc':now.isoformat()})
            self.assertFalse(c.wants_retry(a,{'status':'running'},now))

    def test_lost_POST_response_retains_lock_and_acceptance_unknown(self):
        with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
            root=Path(d)
            stack.enter_context(patch.object(c,'HERE',root));stack.enter_context(patch.object(c,'ROOT',root))
            c.save(root/'bootstrap_release.json',{'code_sha256':{},'data_sha256':{}})
            c.save(root/'authorization.json',{'scope':['private Source']})
            c.save(root/'budget.json',{'GPU_new_reserved_seconds':14400})
            c.save(root/'clock.json',{'deadline_utc':(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()})
            def build(a):
                c.save(a/'spec.json',{'dataset_inputs':[],'kernel_inputs':[],'docker_image':'test-image'})
                c.save(a/'notebook.ipynb',{'cells':[]})
            stack.enter_context(patch.object(c.build_bootstrap,'build',side_effect=build))
            stack.enter_context(patch.object(c.shutil,'disk_usage',return_value=types.SimpleNamespace(free=20*1024**3)))
            stack.enter_context(patch.object(c,'token',return_value='TEST-ONLY'))
            stack.enter_context(patch.object(c,'live_slots',return_value=([{'ref':c.OWNER+'/defence-ai566'}],[])))
            stack.enter_context(patch.object(c.subprocess,'run'))
            def lost(req,**kwargs):
                folder=root/'bootstrap_runs/001/job01'
                assert (folder/'post_once.lock').exists()
                assert c.read(folder/'post.json')['status']=='acceptance_unknown'
                payload=json.loads(req.data)
                assert payload['enableGpu'] is False and payload['enableInternet'] is False
                raise TimeoutError('lost response')
            network=stack.enter_context(patch.object(c,'open_api',side_effect=lost))
            attempt=c.post(1)
            self.assertEqual(network.call_count,1)
            self.assertEqual(c.read(attempt/'job01/post_exception.json')['acceptance_unknown'],True)
            self.assertEqual(c.read(attempt/'job01/execution.json')['slug'],'defence-ai567')
            self.assertTrue((attempt/'job01/post_once.lock').exists())
            self.assertNotIn('TEST-ONLY',''.join(p.read_text() for p in attempt.rglob('*') if p.is_file()))


if __name__=='__main__':unittest.main()
