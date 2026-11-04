"""精算前に全原票・版・入力・独立GETを照合する。"""
import hashlib,json,tempfile
from pathlib import Path
from common import save
from settle_pair import audit_attempt,ReservationError
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as d:
 a=Path(d);job=a/'job01';job.mkdir();(job/'post_once.lock').write_text('synthetic\n')
 cells=[{'cell_type':'code','source':'pass\n'} for _ in range(4)];nb={'cells':cells};save(a/'notebook.ipynb',nb);save(a/'spec.json',{})
 hashes=[hashlib.sha256(b'pass\n').hexdigest()]*4
 e={'kind':'smoke','slug':'defence-ai500','version':1,'lease_seconds':3300,'notebook_sha256':sha(a/'notebook.ipynb'),'spec_sha256':sha(a/'spec.json'),'cell_sha256':hashes}
 req={'slug':'masahirotatsuta/defence-ai500','enableGpu':True,'enableInternet':True,'dockerImage':'image','kernelDataSources':['source'],'datasetDataSources':['dataset'],'sessionTimeoutSeconds':3300,'text':json.dumps(nb,ensure_ascii=False)}
 save(job/'execution.json',e);save(job/'request.json',req);save(a/'watch_state.json',{'remote_status':'complete','all_api_recovered':True})
 arc=job/'recovered';meta={'ref':req['slug'],'currentVersionNumber':1,'isPrivate':True,'enableGpu':True,'enableTpu':False,'enableInternet':True,'dockerImage':'image','kernelDataSources':['source'],'datasetDataSources':['dataset']}
 save(arc/'status.json',{'status':'complete'});save(arc/'metadata.json',meta);save(arc/'notebook.ipynb',nb);save(arc/'kernel-log.json',[{'time':5.5,'data':'OUT'}]);save(arc/'output-list.json',[{'fileName':'output.txt'}]);(arc/'files').mkdir();(arc/'files/output.txt').write_text('verified')
 files=['status.json','metadata.json','notebook.ipynb','kernel-log.json','output-list.json','files/output.txt'];save(arc/'inventory.json',{n:{'bytes':(arc/n).stat().st_size,'sha256':sha(arc/n)} for n in files})
 result=audit_attempt(a,lambda ref:{'metadata':meta,'status':'complete'});assert result['kernel_ref']==req['slug'] and result['gpu_log_elapsed_lower_bound_seconds']=='5.5'
 try:audit_attempt(a,lambda ref:{'metadata':meta,'status':'error'});raise AssertionError('different live status accepted')
 except ReservationError:pass
 (arc/'files/output.txt').write_text('changed')
 try:audit_attempt(a,lambda ref:{'metadata':meta,'status':'complete'});raise AssertionError('altered output accepted')
 except ReservationError:pass
print('settlement audit: complete originals and live metadata pass; altered output rejected')
