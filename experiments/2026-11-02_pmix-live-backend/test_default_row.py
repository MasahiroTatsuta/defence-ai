"""一覧の不明行と古い404 cacheは空き枠として数えない。"""
import json,tempfile,urllib.error
from pathlib import Path
import platform_api as p

with tempfile.TemporaryDirectory() as d:
 p.HERE=Path(d)
 p.listing=lambda *args:[{'id':0,'ref':'','slug':'','author':'','currentVersionNumber':0}]
 def no_lookup(*args):raise AssertionError('unidentified ref cannot be queried')
 p.get=no_lookup
 rows,active=p.live_slots('synthetic',Path(d),reserve_default_rows=True)
 assert len(rows)==len(active)==1 and active[0]['unknown_hardware'] is True
 rows,active=p.live_slots('synthetic',Path(d))
 assert len(rows)==len(active)==1 and active[0]['unknown_hardware'] is True
 row={'ref':'owner/old','currentVersionNumber':1,'lastRunTime':'then','enableGpu':True}
 p.listing=lambda *args:[row]
 (Path(d)/'terminal_cache.json').write_text(json.dumps({'owner/old|1|then':'not_found'}))
 calls=[]
 def missing(*args):calls.append(1);raise urllib.error.HTTPError('synthetic',404,'missing',{},None)
 p.get=missing;p.time.sleep=lambda _:None
 _,active=p.live_slots('synthetic',Path(d))
 assert len(calls)==1 and active==[{'ref':'owner/old','status':'not_found','unknown_hardware':True}]
 assert json.loads((Path(d)/'terminal_cache.json').read_text())=={}
 p.get=lambda *args:{'status':'complete'}
 _,active=p.live_slots('synthetic',Path(d))
 assert active==[] and json.loads((Path(d)/'terminal_cache.json').read_text())['owner/old|1|then']=='complete'
print('default row conservatively reserves an unidentified slot')
