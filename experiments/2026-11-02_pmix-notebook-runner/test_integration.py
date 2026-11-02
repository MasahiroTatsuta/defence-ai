"""模擬APIを介して監視→全回収→保存版検査を一巡する。Kaggle通信なし。"""
import copy,hashlib,io,json,tempfile
from pathlib import Path
from monitor import cycle
from recover_and_audit import recover
class Response(io.BytesIO):
 def __enter__(self):return self
 def __exit__(self,*args):self.close()
cells=[{'cell_type':'code','source':['pass\n']} for _ in range(4)]
cellhash=hashlib.sha256(b'pass\n').hexdigest()
metadata={'ref':'o/s','currentVersionNumber':1,'isPrivate':True,'enableGpu':True,'enableTpu':False,'dockerImage':'image','kernelDataSources':['source'],'datasetDataSources':['dataset'],'enableInternet':True}
receipt={'schema':'shared-source-input-v1','status':'all_members_verified','source_output_copies':0,'reference':{'archive':{'sha256':'a'*64},'manifest_sha256':'b'*64}}
spec={'kernel_ref':'o/s','version':1,'docker_image':'image','kernel_inputs':['source'],'dataset_inputs':['dataset'],'internet':True,'cell_sha256':[cellhash]*4,'source_receipt':'files/source.json','source_archive_sha256':'a'*64,'source_manifest_sha256':'b'*64}
def get(url,cred):return {'status':'complete'} if '/status?' in url else {'metadata':metadata,'blob':{'source':json.dumps({'cells':cells})}}
def list_files(*a):return ([{'fileName':'source.json','url':'https://invalid.test/file'}],'[]')
def open_url(*a,**kw):return Response(json.dumps(receipt).encode())
class Backend:
 class BudgetOrSlotUnavailable(Exception):pass
 def __init__(self,root):self.root=root;self.rows=[{'id':'s','post_monotonic':0,'remote_status':'complete','all_api_recovered':False}];self.result=None
 def list_attempts(self):return copy.deepcopy(self.rows)
 def poll(self,a):return {'remote_status':a['remote_status']}
 def recover_all(self,a,status):
  self.result=recover('o','s',self.root,100000,spec,get=get,list_files=list_files,open_url=open_url,credential='fake')
  assert not self.result['main_release'];self.rows[0]['all_api_recovered']=True
with tempfile.TemporaryDirectory() as d:
 backend=Backend(Path(d));result=cycle(backend,400)
 assert result['status']=='all_terminal_and_recovered' and backend.result['status']=='archive_checked_pending_episode_audit'
print('PASS: mocked terminal event → fetch all → inventory/code/input audit; no native or release claim')
