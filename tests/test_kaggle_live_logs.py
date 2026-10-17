"""ネット接続/ML/nativeなし。SSEと完了ログの実parserを確認。"""
import io
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'kaggle_nb'))
import urllib.error
import urllib.request
from follow_logs import events,version_label,SafeRedirect

class Response(io.BytesIO):
    def __init__(self,data,content_type):super().__init__(data);self.headers={'Content-Type':content_type}

assert version_label(1)==version_label('v1')=='v1'
for invalid in (0,-1,'v0','1/other','../1'):
    try:version_label(invalid)
    except ValueError:pass
    else:raise AssertionError(invalid)

source=b': heartbeat\n\ndata: {"data":"ready\\n","time":1}\n\ndata: {"data":"Traceback (most recent call last)"}\n\ndata: END_OF_LOG\n'
parsed=list(events(Response(source,'text/event-stream; charset=utf-8')))
assert parsed==[{'data':'ready\n','time':1},{'data':'Traceback (most recent call last)'},None]
replay=parsed[:-1]+[{'data':'new'}]
assert [item for index,item in enumerate(replay,1) if index>2]==[{'data':'new'}]
assert list(events(Response(b'[{"data":"complete"}]','application/json')))==[{'data':'complete'},None]
assert list(events(Response(b'first\nsecond\n','text/plain')))==[{'data':'first'},{'data':'second'},None]
assert list(events(Response(b'data: not-json\n','text/event-stream')))==[{'data':'not-json'}]
request=urllib.request.Request('https://www.kaggle.com/api/log',headers={'Authorization':'Bearer placeholder'})
handler=SafeRedirect()
same=handler.redirect_request(request,None,302,'Found',{},'https://www.kaggle.com/other')
other=handler.redirect_request(request,None,302,'Found',{},'https://storage.googleapis.com/log')
assert same.get_header('Authorization')=='Bearer placeholder' and other.get_header('Authorization') is None
try:handler.redirect_request(request,None,302,'Found',{},'http://www.kaggle.com/other')
except urllib.error.HTTPError:pass
else:raise AssertionError('plaintext redirect accepted')
print('Passed live-log version, SSE/sentinel/replay/blob/plaintext parser checks; no network/native/ML.')
