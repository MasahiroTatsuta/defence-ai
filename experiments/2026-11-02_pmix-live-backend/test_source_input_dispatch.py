"""固定Input・保守枠・Source新方式のPOSTを通信なしで検査。"""
import io,json,tempfile
from pathlib import Path
import source_input_dispatcher as s
class Response(io.BytesIO):
 def __enter__(self):return self
 def __exit__(self,*args):self.close()
weight=(s.ROOT/'experiments/2026-11-02_pmix-pipeline/candidate/repo/B26/model.pth').read_bytes()
with tempfile.TemporaryDirectory() as d:
 s.HERE=Path(d);s.verified_tls=lambda:None;s.token=lambda:'synthetic-only'
 s.live_slots=lambda *args,**kwargs:([{'ref':'masahirotatsuta/defence-ai494'}],[{'ref':'','unknown_hardware':True}])
 s.get=lambda url,cred:({'metadata':{'ref':s.INPUT,'currentVersionNumber':1,'isPrivate':True}} if '/pull?' in url else {'status':'complete'})
 s.fetch_files=lambda *args:([{'fileName':'x/main/B/training/policies/checkpoints/Learner-26.pth','url':'synthetic'}],None)
 s.urllib.request.urlopen=lambda *args,**kwargs:Response(weight)
 s.open_api=lambda *args,**kwargs:Response(b'{"versionNumber":1}')
 for num in (494,495):
  job=s.HERE/f'runs/source_defence-ai{num}/job01';job.mkdir(parents=True)
  s.save(job/'execution.json',{'kind':'sources','slug':f'defence-ai{num}'})
 first=s.start();req=json.loads((first/'job01/request.json').read_text())
 assert req['kernelDataSources']==[s.INPUT] and req['isPrivate'] and not req['enableGpu'] and not req['enableInternet']
 assert len(req['text'])<600000 and (first/'job01/post_once.lock').exists()
 proof=list(s.HERE.glob('source_preflight_*/input_proof.json'))[0]
 assert s.read(proof)['reserved_cpu_before_new']==3
 (first/'response_watch').mkdir();s.save(first/'response_watch/snapshot_inventory.json',{})
 second=s.repost(first);req2=s.read(second/'job01/request.json')
 assert all(req[k]==req2[k] for k in req if k not in ('slug','newTitle'))
 try:s.repost(first);raise AssertionError('third input Source accepted')
 except s.ReservationError:pass
print('input Source mock: verified B26, three conservative slots, small private/offline CPU POST')
