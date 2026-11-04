"""受付不明版の404は終端ではなく300秒監視を継続する。"""
import tempfile, urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
import backend
from common import save, stamp

with tempfile.TemporaryDirectory() as directory:
    attempt = Path(directory)
    (attempt / 'job01').mkdir()
    (attempt / 'job01/post_once.lock').write_text(stamp() + '\n')
    save(attempt / 'job01/execution.json', {'kind': 'sources'})
    backend.token = lambda: 'synthetic-only'
    def missing(*args):
        raise urllib.error.HTTPError('https://example.invalid', 404, 'missing', {}, None)
    backend.get = missing
    state = backend.Backend().poll({'id': str(attempt), 'slug': 'synthetic', 'version': 1})
    assert state['remote_status'] == 'not_found'
    assert state['last_saved_progress_monotonic'] is not None
    assert (attempt / 'response_watch/state.json').exists()
    (attempt / 'job01/post_once.lock').write_text((datetime.now(timezone.utc) - timedelta(seconds=301)).isoformat() + '\n')
    state = backend.Backend().poll({'id': str(attempt), 'slug': 'synthetic', 'version': 1})
    assert state['remote_status'] == 'not_found'
    assert (attempt / 'response_watch/snapshot_inventory.json').exists()
    assert (attempt / 'response_watch/snapshot/job01/post_once.lock').exists()
print('404 stays nonterminal and response timer continues')
