"""テスト専用APIとURLを使い、回収/失敗/原本保全を検査する。"""
import io,json,tempfile
from pathlib import Path
from recover_all import fetch
class Response(io.BytesIO):
 def __enter__(self):return self
 def __exit__(self,*args):self.close()
def get(url,token):
 assert token=='synthetic-not-secret'
 return {'status':'complete'} if '/status?' in url else {'metadata':{'ref':'o/s'},'blob':{'source':'{}'}}
def outputs(owner,slug,token):return ([{'fileName':'x/a.json','url':'https://invalid.test/one'}],'[]')
def open_url(url,timeout):return Response(b'{"x":1}')
with tempfile.TemporaryDirectory() as d:
 p=Path(d);r=fetch('o','s',p,10000,get=get,list_files=outputs,open_url=open_url,credential='synthetic-not-secret')
 assert r['file_count']==1 and (p/'files/x/a.json').read_bytes()==b'{"x":1}'
 assert 'https://invalid.test' not in (p/'output-list.json').read_text()
 assert fetch('o','s',p,10000,get=get,list_files=outputs,open_url=open_url,credential='synthetic-not-secret')==r
 (p/'status.json').write_text('{}')
 try:fetch('o','s',p,10000,get=get,list_files=outputs,open_url=open_url,credential='synthetic-not-secret');raise AssertionError('overwrite accepted')
 except ValueError:pass
with tempfile.TemporaryDirectory() as d:
 try:fetch('o','s',d,10000,get=get,list_files=lambda *a:([{'fileName':'../escape','url':'x'}],None),open_url=open_url,credential='synthetic-not-secret');raise AssertionError('path traversal accepted')
 except ValueError:pass
print('PASS: output recovery, immutable snapshot, URL stripping, path traversal rejection')
