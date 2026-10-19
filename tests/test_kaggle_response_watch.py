"""無応答境界・偽のrunning応答・終端優先・原本保全の回帰。nativeなし。"""
from datetime import datetime, timedelta, timezone
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / 'kaggle_nb/response_watch.py'
spec = importlib.util.spec_from_file_location('response_watch', MODULE)
watch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(watch)


class ResponseTests(unittest.TestCase):
    def setUp(self):
        self.started = datetime(2026, 10, 20, tzinfo=timezone.utc)

    def test_no_start_response_threshold_and_running_does_not_reset(self):
        for seconds, expected in [(299.999, 'responsive'), (300, 'retry_required'), (600, 'retry_required')]:
            result = watch.assess(self.started.isoformat(), {'last_checked_utc': (self.started + timedelta(seconds=seconds)).isoformat()}, 'running', self.started + timedelta(seconds=seconds))
            self.assertEqual(result['status'], expected)

    def test_only_new_saved_log_resets_timer(self):
        live = dict(event_count=2, last_event_utc=(self.started + timedelta(seconds=250)).isoformat())
        self.assertEqual(watch.assess(self.started.isoformat(), live, 'running', self.started + timedelta(seconds=500))['status'], 'responsive')
        self.assertEqual(watch.assess(self.started.isoformat(), live, 'running', self.started + timedelta(seconds=550))['status'], 'retry_required')

    def test_terminal_prioritizes_recovery(self):
        for status in watch.TERMINAL:
            self.assertEqual(watch.assess(self.started.isoformat(), {}, status, self.started + timedelta(days=1))['status'], 'terminal')

    def test_retry_snapshot_is_once_and_old_originals_unchanged(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'job01').mkdir()
            (root / 'job01/post_once.lock').write_text((datetime.now(timezone.utc) - timedelta(hours=1)).isoformat())
            source = root / 'watch_state.json'
            source.write_text(json.dumps(dict(remote_status='running')))
            original = source.read_bytes()
            self.assertEqual(watch.check(root)['status'], 'retry_required')
            request = (root / 'response_watch/retry_request.json').read_bytes()
            source.write_text(json.dumps(dict(remote_status='running', checked_utc='later')))
            watch.check(root)
            self.assertEqual((root / 'response_watch/retry_request.json').read_bytes(), request)
            self.assertEqual((root / 'response_watch/snapshot/watch_state.json').read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
