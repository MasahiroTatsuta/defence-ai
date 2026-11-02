"""実backendをmock API/SSEでテスト。ネットワーク/トークンなし。"""
import json,sys,tempfile
from datetime import datetime,timezone,timedelta
from pathlib import Path
import backend,dispatcher
from common import save
from kaggle_nb.gpu_reservation import ReservationError
with tempfile.TemporaryDirectory() as d:
 root=Path(d);p=root/'attempt';job=p/'job01';job.mkdir(parents=True);(p/'live').mkdir()
 (job/'post_once.lock').write_text((datetime.now(timezone.utc)-timedelta(seconds=301)).isoformat()+'\n')
 save(job/'execution.json',{'slug':'synthetic','version':1,'kind':'smoke','lease_seconds':6900,'all_raw_cap_bytes':1024})
 save(p/'live/state.json',{'event_count':0})
 b=backend.Backend();b._follow=lambda attempt:None
 oldget,oldtoken=backend.get,backend.token
 try:
  backend.get=lambda *args,**kwargs:{'status':'running'};backend.token=lambda:'synthetic'
  a={'id':str(p),'slug':'synthetic','version':1,'post_monotonic':0};state=b.poll(a)
  assert state['remote_status']=='running' and (p/'response_watch/retry_request.json').exists()
  b.preserve_snapshot_and_post_lock(a)
 finally:backend.get,backend.token=oldget,oldtoken
 old_here=dispatcher.HERE
 try:
  dispatcher.HERE=root
  try:dispatcher.release_check(p);raise AssertionError('missing release accepted')
  except ReservationError:pass
 finally:dispatcher.HERE=old_here
print('backend: running is not progress; response snapshot generated; missing release rejected before API')
