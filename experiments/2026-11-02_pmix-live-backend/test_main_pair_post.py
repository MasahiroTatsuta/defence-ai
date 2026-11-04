import io,json,tempfile
from pathlib import Path
import initial_pair as p
from kaggle_nb.gpu_reservation import collect
class Response(io.BytesIO):
 def __enter__(self):return self
 def __exit__(self,*args):self.close()
for unknown in (False,True):
 with tempfile.TemporaryDirectory() as tmp:
  p.HERE=Path(tmp);prepared={};plan={'schema':'pmix-main-pair-v1','jobs':{}};calls=[]
  for i,role in enumerate(('Ctrain','Pmix')):
   a=p.HERE/'prepared_main'/role;slug='main'+str(i)
   e={'kind':'main','role':role,'slug':slug,'version':1,'lease_seconds':12880};req={'slug':p.OWNER+'/'+slug,'enableGpu':True,'machineShape':'NvidiaTeslaT4','sessionTimeoutSeconds':12880}
   p.save(a/'job01/execution.json',e);p.save(a/'job01/request.json',req);plan['jobs'][role]={'prepared':str(a.relative_to(p.HERE)),'sha256':{'job01/execution.json':p.sha(a/'job01/execution.json'),'job01/request.json':p.sha(a/'job01/request.json')}};prepared[role]=(a,e,req)
  p.save(p.HERE/'main_pair_plan.json',plan)
  def post(request,**kwargs):
   calls.append(request)
   ledger=collect([p.HERE],{},p.OWNER);assert len(ledger['bookings'])==2 and sum(x['lease_seconds'] for x in ledger['bookings'])==25760
   if unknown:raise OSError('synthetic unknown acceptance')
   return Response(b'{"versionNumber":1,"error":""}')
  p.open_api=post;posted=p.post_prepared('main',('Ctrain','Pmix'),prepared,'synthetic-only')
  assert len(calls)==len(posted)==(1 if unknown else 2)
  assert (p.HERE/'main_pair_reservation.json').exists()
  if unknown:assert (Path(posted[0])/'job01/acceptance_unknown.json').exists()
print('main POST: both 12880s leases durable before first POST; unknown first acceptance blocks second but retains both reservations')
