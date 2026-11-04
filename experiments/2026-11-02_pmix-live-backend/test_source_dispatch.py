"""mockでSourceのprivate CPU POST・同条件retry・重複拒否を検査。通信なし。"""
import io,json,tempfile
from pathlib import Path
import source_dispatcher as s
class Response(io.BytesIO):
 def __enter__(self):return self
 def __exit__(self,*a):self.close()
with tempfile.TemporaryDirectory() as d:
 s.HERE=Path(d);s.verified_tls=lambda:None;s.token=lambda:'synthetic-only';s.live_slots=lambda cred,snap,**kw:([{'ref':'masahirotatsuta/defence-ai1'}],[])
 s.open_api=lambda req,timeout:Response(b'{"versionNumber":1}')
 first=s.start();r=json.loads((first/'job01/request.json').read_text())
 assert r['isPrivate'] is True and r['enableGpu'] is False and r['enableInternet'] is False and (first/'job01/post_once.lock').exists()
 (first/'response_watch').mkdir();(first/'response_watch/snapshot_inventory.json').write_text('{}')
 s.live_slots=lambda cred,snap,**kw:([{'ref':'masahirotatsuta/defence-ai1'}],[{'ref':'','unknown_hardware':True} for _ in range(4)])
 try:s.repost(first);raise AssertionError('unidentified rows and old attempt did not consume CPU slots')
 except s.ReservationError:pass
 s.live_slots=lambda cred,snap,**kw:([{'ref':'masahirotatsuta/defence-ai1'}],[{'ref':'','unknown_hardware':True}])
 second=s.repost(first);q=json.loads((second/'job01/request.json').read_text())
 for key in r:
  if key not in ('slug','newTitle'):assert r[key]==q[key]
 try:s.repost(first);raise AssertionError('extra retry accepted')
 except s.ReservationError:pass
print('mock source: private/offline CPU, retry identical, two-attempt cap passed')
