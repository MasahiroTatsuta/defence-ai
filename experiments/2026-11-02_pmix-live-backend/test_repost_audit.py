"""GPU同条件再POSTで監査仕様を新しい版に引き継ぐ。模擬通信のみ。"""
import io,tempfile
from pathlib import Path
import dispatcher as d
class Response(io.BytesIO):
 def __enter__(self):return self
 def __exit__(self,*a):self.close()
with tempfile.TemporaryDirectory() as folder:
 root=Path(folder).resolve();d.ROOT=root;d.HERE=root/'live';d.HERE.mkdir()
 original=d.HERE/'runs/initial_defence-ai500';job=original/'job01';job.mkdir(parents=True)
 d.save(original/'notebook.ipynb',{'cells':[]});d.save(original/'spec.json',{});d.save(original/'audit_spec.json',{'kernel_ref':'masahirotatsuta/defence-ai500','source_archive_sha256':'source','cell_sha256':['a']})
 (original/'response_watch').mkdir();d.save(original/'response_watch/snapshot_inventory.json',{});(job/'post_once.lock').write_text('synthetic\n')
 e={'kind':'smoke','role':'Ctrain','slug':'defence-ai500','version':1,'lease_seconds':3300};req={'slug':'masahirotatsuta/defence-ai500','newTitle':'defence-ai500'}
 d.save(job/'execution.json',e);d.save(job/'request.json',req)
 history=root/'experiments/2026-10-29_o1-raw-cpu-plan';d.save(history/'final_independent_verification.json',{});d.save(history/'completion.json',{'gpu_total_seconds':39120.573,'final_independent_verification_sha256':d.sha(history/'final_independent_verification.json')})
 release={'future_gpu_seconds':32160,'input_versions':{},'dataset_versions':{},'historical_completion_sha256':d.sha(history/'completion.json'),'historical_verification_sha256':d.sha(history/'final_independent_verification.json')}
 d.save(d.HERE/'quota_initial.json',{'quotaRefreshTime':'epoch'});d.release_check=lambda original:(release,{}, {},e,req);d.verified_tls=lambda:None;d.token=lambda:'synthetic-only';d.live_slots=lambda *a:([{'ref':'masahirotatsuta/defence-ai500'}],[])
 d.get=lambda *a:{};d.collect=lambda *a:{};d.assess_two_epoch=lambda *a,**kw:{'permitted':True};d.listing=lambda *a:[];d.open_api=lambda *a,**kw:Response(b'{"versionNumber":1,"error":""}')
 new=d.repost(original);audit=d.read(new/'audit_spec.json')
 assert audit=={'kernel_ref':'masahirotatsuta/defence-ai501','source_archive_sha256':'source','cell_sha256':['a']}
 assert (new/'job01/post_once.lock').is_file() and d.read(new/'job01/execution.json')['retry_of']=='runs/initial_defence-ai500'
print('GPU retry: new POST retains source/cell audit with the new kernel identity')
