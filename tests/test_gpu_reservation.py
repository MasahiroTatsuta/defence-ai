import copy,hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from kaggle_nb.gpu_reservation import collect,assess,require,ReservationError,booking_lock,key,cancel_prepared
OWNER='masahirotatsuta'
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def quota(used=0,reserved=0,epoch='epoch1',total=108000):
 def d(x):return dict(seconds=int(x),nanos=round((x-int(x))*1e9))
 return dict(quotaRefreshTime=epoch,gpuQuota=dict(timeUsed=d(used),timeReserved=d(reserved),totalTimeAllowed=d(total)))
def booking(root,name='01',slug='test1',posted=True,gpu=True,version=1,lease=3600):
 job=root/'runs'/name/'job01';job.mkdir(parents=True)
 e=dict(kind='smoke' if gpu else 'sources',slug=slug,version=version,lease_seconds=lease)
 save(job/'execution.json',e)
 save(job/'request.json',dict(slug=OWNER+'/'+slug,enableGpu=gpu,machineShape='NvidiaTeslaT4' if gpu else 'None',sessionTimeoutSeconds=lease))
 if posted:(job/'post_once.lock').write_text('2026-10-28T00:00:00+00:00\n')
 return job
class ReservationTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.base=quota()
 def tearDown(self):self.tmp.cleanup()
 def collect(self):return collect([self.root],self.base,OWNER)
 def report(self,new=3600,future=25200,q=None,exclude=None):return assess(self.collect(),self.base,q or quota(),new_lease_seconds=new,future_seconds=future,exclude_key=exclude)
 def test_queued_gpu_false_reserved_zero_incident(self):
  old=ROOT/'experiments/2026-10-28_o1-through-zip/runs/002_smoke/job01'
  job=booking(self.root,slug='defence-ai454')
  for n in ['execution.json','request.json','post_once.lock']:(job/n).write_bytes((old/n).read_bytes())
  # 実事故の所有一覧はfalse/version0、quota予約0だった。いずれも解放根拠に使わない。
  listing=json.loads((ROOT/'experiments/2026-10-28_o1-through-zip/runs/004_smoke/job01/preflight/kernels-page1.json').read_bytes())
  row=next(x for x in listing if x['ref']==OWNER+'/defence-ai454');self.assertFalse(row['enableGpu']);self.assertEqual(row['currentVersionNumber'],0)
  r=self.report();self.assertEqual(r['total_upper_bound_seconds'],32400);self.assertFalse(r['permitted'])
  with self.assertRaises(ReservationError):require(r)
 def test_prepared_booking_reserves_before_post(self):
  booking(self.root,posted=False);self.assertEqual(self.report()['local_unsettled_full_lease_seconds'],3600)
 def test_missing_request_keeps_execution_reservation(self):
  p=booking(self.root);(p/'request.json').unlink();self.assertEqual(self.report()['local_unsettled_full_lease_seconds'],3600)
 def test_acceptance_unknown_keeps_reservation(self):
  p=booking(self.root);save(p/'post.json',dict(status='acceptance_unknown'));self.assertFalse(self.report()['permitted'])
 def test_terminal_without_settlement_still_reserves(self):
  p=booking(self.root);save(p/'recovered/status.json',dict(status='error'));r=self.report();self.assertEqual(r['local_unsettled_full_lease_seconds'],3600);self.assertTrue(r['concurrency_fits'])
 def test_watch_terminal_does_not_release(self):
  p=booking(self.root);save(p.parent/'watch_state.json',dict(status='complete',remote_status='complete'));self.assertEqual(self.report()['local_unsettled_full_lease_seconds'],3600)
 def test_same_saved_version_alias_counted_once(self):
  booking(self.root);booking(self.root,name='02');self.assertEqual(len(self.collect()['bookings']),1)
 def test_different_versions_counted_separately(self):
  booking(self.root);booking(self.root,name='02',version=2);self.assertEqual(self.report()['local_unsettled_full_lease_seconds'],7200)
 def test_conflicting_alias_rejected(self):
  booking(self.root);booking(self.root,name='02',lease=3500)
  with self.assertRaises(ReservationError):self.collect()
 def test_false_request_cannot_downgrade_gpu(self):
  p=booking(self.root);r=json.loads((p/'request.json').read_text());r['enableGpu']=False;save(p/'request.json',r)
  with self.assertRaises(ReservationError):self.collect()
 def test_post_without_execution_refused(self):
  p=booking(self.root);(p/'execution.json').unlink()
  with self.assertRaises(ReservationError):self.collect()
 def test_external_reservation_not_assumed_overlap(self):
  booking(self.root);self.assertEqual(self.report(q=quota(reserved=3600))['total_upper_bound_seconds'],36000)
 def test_cpu_booking_does_not_use_gpu(self):
  booking(self.root,gpu=False);self.assertTrue(self.report()['permitted'])
 def test_input_source_booking_remains_cpu_and_cannot_hide_gpu(self):
  p=booking(self.root,gpu=False);e=json.loads((p/'execution.json').read_text());e['kind']='sources_input';save(p/'execution.json',e)
  self.assertFalse(self.collect()['bookings'][0]['gpu']);self.assertTrue(self.report()['permitted'])
  r=json.loads((p/'request.json').read_text());r['enableGpu']=True;save(p/'request.json',r)
  with self.assertRaises(ReservationError):self.collect()
 def test_pair_intent_reserves_both_even_before_post_and_deduplicates(self):
  plan={'schema':'pmix-initial-pair-v1','jobs':{}};jobs=[]
  for i,role in enumerate(('Ctrain','Pmix')):
   rel=Path('prepared_pair')/role;job=self.root/rel/'job01';slug='pair'+str(i)
   e={'kind':'smoke','role':role,'slug':slug,'version':1,'lease_seconds':3300};req={'slug':OWNER+'/'+slug,'enableGpu':True,'machineShape':'NvidiaTeslaT4','sessionTimeoutSeconds':3300}
   save(job/'execution.json',e);save(job/'request.json',req)
   pins={'job01/execution.json':sha(job/'execution.json'),'job01/request.json':sha(job/'request.json')}
   plan['jobs'][role]={'prepared':str(rel),'sha256':pins};jobs.append({'role':role,'slug':slug,'execution_sha256':pins['job01/execution.json'],'request_sha256':pins['job01/request.json']})
  save(self.root/'initial_pair_plan.json',plan);save(self.root/'initial_pair_reservation.json',{'schema':'pmix-initial-pair-reservation-v1','plan_sha256':sha(self.root/'initial_pair_plan.json'),'jobs':jobs})
  rows=self.collect()['bookings'];self.assertEqual(len(rows),2);self.assertEqual(sum(x['lease_seconds'] for x in rows),6600)
  real=booking(self.root,slug='pair0',lease=3300);e=json.loads((real/'execution.json').read_text());e['role']='Ctrain';save(real/'execution.json',e)
  rows=self.collect()['bookings'];self.assertEqual(len(rows),2);self.assertEqual({x['state'] for x in rows},{'prepared','acceptance_unknown'})
  (self.root/'prepared_pair/Pmix/job01/request.json').write_text('{}')
  with self.assertRaises(ReservationError):self.collect()
 def test_route_pair_intent_reserves_both_before_post(self):
  plan={'schema':'pmix-route-pair-v1','jobs':{}};jobs=[]
  for i,role in enumerate(('Pmix-route0','Pmix-route4')):
   rel=Path('prepared_route')/role;job=self.root/rel/'job01';slug='route'+str(i)
   save(job/'execution.json',{'kind':'smoke','role':role,'slug':slug,'version':1,'lease_seconds':2300});save(job/'request.json',{'slug':OWNER+'/'+slug,'enableGpu':True,'machineShape':'NvidiaTeslaT4','sessionTimeoutSeconds':2300})
   pins={'job01/execution.json':sha(job/'execution.json'),'job01/request.json':sha(job/'request.json')};plan['jobs'][role]={'prepared':str(rel),'sha256':pins};jobs.append({'role':role,'slug':slug,'execution_sha256':pins['job01/execution.json'],'request_sha256':pins['job01/request.json']})
  save(self.root/'route_pair_plan.json',plan);save(self.root/'route_pair_reservation.json',{'schema':'pmix-route-pair-reservation-v1','plan_sha256':sha(self.root/'route_pair_plan.json'),'jobs':jobs})
  rows=self.collect()['bookings'];self.assertEqual(len(rows),2);self.assertEqual(sum(x['lease_seconds'] for x in rows),4600)
 def test_prepared_current_excluded_once_before_post(self):
  booking(self.root,posted=False);r=self.report(exclude=key(OWNER+'/test1',1));self.assertEqual(r['total_upper_bound_seconds'],28800);self.assertTrue(r['permitted'])
 def test_main_intent_reserves_two_full_leases_before_either_post(self):
  plan={'schema':'pmix-main-pair-v1','jobs':{}};jobs=[]
  for i,role in enumerate(('Ctrain','Pmix')):
   rel=Path('prepared_main')/role;job=self.root/rel/'job01';slug='main'+str(i)
   save(job/'execution.json',{'kind':'main','role':role,'slug':slug,'version':1,'lease_seconds':12880});save(job/'request.json',{'slug':OWNER+'/'+slug,'enableGpu':True,'machineShape':'NvidiaTeslaT4','sessionTimeoutSeconds':12880})
   pins={'job01/execution.json':sha(job/'execution.json'),'job01/request.json':sha(job/'request.json')};plan['jobs'][role]={'prepared':str(rel),'sha256':pins};jobs.append({'role':role,'slug':slug,'execution_sha256':pins['job01/execution.json'],'request_sha256':pins['job01/request.json']})
  save(self.root/'main_pair_plan.json',plan);save(self.root/'main_pair_reservation.json',{'schema':'pmix-main-pair-reservation-v1','plan_sha256':sha(self.root/'main_pair_plan.json'),'jobs':jobs})
  rows=self.collect()['bookings'];self.assertEqual(len(rows),2);self.assertEqual(sum(x['lease_seconds'] for x in rows),25760)
  self.assertTrue(all(x['gpu'] and x['state']=='prepared' for x in rows))
  save(self.root/'prepared_main/Pmix/job01/request.json',{})
  with self.assertRaises(ReservationError):self.collect()
 def test_quota_epoch_change_refused(self):
  with self.assertRaises(ReservationError):self.report(q=quota(epoch='epoch2'))
 def test_regression_below_initial_counter_refused(self):
  with self.assertRaises(ReservationError):assess(dict(bookings=[],settled_floor_seconds=0),quota(100),quota(99),new_lease_seconds=1,future_seconds=0)
 def test_nonfinite_and_negative_usage_refused(self):
  for value in [-1,float('nan'),float('inf')]:
   q=quota();q['gpuQuota']['timeUsed']={'seconds':value}
   with self.subTest(value=value),self.assertRaises(ReservationError):self.report(q=q)
 def test_one_nanosecond_over_cap_is_refused(self):
  q=quota();q['gpuQuota']['timeUsed']=dict(seconds=0,nanos=1)
  self.assertFalse(self.report(q=q)['budget_fits'])
 def test_provider_quota_is_separate_limit(self):
  self.assertFalse(self.report(q=quota(total=28799))['budget_fits'])
 def test_actual_completed_failures_keep_791_seconds(self):
  root=ROOT/'experiments/2026-10-28_o1-through-zip';base=json.loads((root/'quota_initial.json').read_bytes());q=json.loads((root/'quota_final.json').read_bytes());ledger=collect([root],base,OWNER)
  self.assertEqual(ledger['settled_floor_seconds'],791.355);self.assertTrue(all(r['state']=='settled' for r in ledger['bookings']))
  r=assess(ledger,base,q,new_lease_seconds=3600,future_seconds=25200);self.assertFalse(r['budget_fits']);self.assertEqual(r['max_new_lease_seconds'],2808)
  self.assertTrue(assess(ledger,base,q,new_lease_seconds=2808,future_seconds=25200)['permitted'])
  stale=copy.deepcopy(q);stale['gpuQuota']['timeUsed']={};self.assertEqual(assess(ledger,base,stale,new_lease_seconds=2808,future_seconds=25200)['settled_or_reported_spent_seconds'],791.355)
 def test_unposted_prepared_can_be_cancelled_with_sha_receipt(self):
  p=booking(self.root,posted=False);cancel_prepared(p/'execution.json');self.assertEqual(self.collect()['bookings'][0]['state'],'cancelled_before_post');self.assertTrue(self.report()['permitted'])
 def test_cancel_outside_booking_layout_refused(self):
  p=self.root/'execution.json';save(p,{})
  with self.assertRaises(ReservationError):cancel_prepared(p)
 def test_acceptance_unknown_cannot_be_cancelled(self):
  p=booking(self.root)
  with self.assertRaises(ReservationError):cancel_prepared(p/'execution.json')
 def test_cancellation_does_not_hide_modified_request(self):
  p=booking(self.root,posted=False);cancel_prepared(p/'execution.json');(p/'request.json').write_text('{}')
  with self.assertRaises((ReservationError,KeyError)):self.collect()
 def settled_fixture(self):
  p=booking(self.root);save(self.root/'quota_initial.json',self.base);save(self.root/'quota_final.json',quota(100))
  save(p/'recovered/status.json',dict(status='error'));save(p/'recovered/metadata.json',dict(ref=OWNER+'/test1',currentVersionNumber=1,enableGpu=True))
  inv={n:dict(bytes=(p/'recovered'/n).stat().st_size,sha256=sha(p/'recovered'/n)) for n in ['status.json','metadata.json']};save(p/'recovered/inventory.json',inv)
  save(self.root/'independent_verification.json',dict(status='all_submitted_versions_all_originals_independently_verified',quota_final_sha256=sha(self.root/'quota_final.json'),reported_gpu_usage_seconds=100,attempts=[dict(remote_status='error',kernel_ref=OWNER+'/test1',inventory_sha256=sha(p/'recovered/inventory.json'))]))
  return p
 def test_terminal_audit_and_quota_release_only_together(self):
  self.settled_fixture();self.assertEqual(self.collect()['settled_floor_seconds'],100);self.assertEqual(self.report()['local_unsettled_full_lease_seconds'],0)
 def test_altered_recovered_inventory_cannot_release(self):
  p=self.settled_fixture();save(p/'recovered/inventory.json',{})
  with self.assertRaises(ReservationError):self.collect()
 def test_altered_quota_receipt_cannot_erase_spend(self):
  self.settled_fixture();save(self.root/'quota_final.json',quota())
  with self.assertRaises(ReservationError):self.collect()
 def test_route_settlement_extends_without_overwriting_initial(self):
  self.settled_fixture();initial=(self.root/'independent_verification.json').read_bytes();p=booking(self.root,name='02',slug='test2',lease=2300)
  save(p/'recovered/status.json',dict(status='complete'));save(p/'recovered/metadata.json',dict(ref=OWNER+'/test2',currentVersionNumber=1,enableGpu=True))
  inv={n:dict(bytes=(p/'recovered'/n).stat().st_size,sha256=sha(p/'recovered'/n)) for n in ('status.json','metadata.json')};save(p/'recovered/inventory.json',inv)
  save(self.root/'route_quota_final.json',quota(200));items=json.loads(initial)['attempts']+[dict(remote_status='complete',kernel_ref=OWNER+'/test2',inventory_sha256=sha(p/'recovered/inventory.json'))]
  route={'status':'all_submitted_versions_all_originals_independently_verified','quota_final_sha256':sha(self.root/'route_quota_final.json'),'reported_gpu_usage_seconds':200,'attempts':items};save(self.root/'route_independent_verification.json',route)
  result=self.collect();self.assertEqual(result['settled_floor_seconds'],200);self.assertTrue(all(x['state']=='settled' for x in result['bookings']));self.assertEqual((self.root/'independent_verification.json').read_bytes(),initial)
  save(self.root/'route_quota_final.json',quota(50));route.update(quota_final_sha256=sha(self.root/'route_quota_final.json'),reported_gpu_usage_seconds=50);save(self.root/'route_independent_verification.json',route)
  with self.assertRaises(ReservationError):self.collect()
 def test_prepare_and_push_mutual_exclusion(self):
  script='import fcntl,sys; f=open(sys.argv[1],"a");\ntry: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)\nexcept BlockingIOError: sys.exit(7)'
  p=self.root/'.gpu_booking.lock'
  with booking_lock(self.root):self.assertEqual(subprocess.run([sys.executable,'-c',script,str(p)]).returncode,7)
  self.assertEqual(subprocess.run([sys.executable,'-c',script,str(p)]).returncode,0)
 def test_main_settlement_keeps_prior_usage_and_cannot_regress(self):
  self.settled_fixture();before=(self.root/'independent_verification.json').read_bytes();prior=json.loads(before)
  save(self.root/'main_quota_final.json',quota(300));proof=dict(prior,quota_final_sha256=sha(self.root/'main_quota_final.json'),reported_gpu_usage_seconds=300)
  save(self.root/'main_independent_verification.json',proof)
  self.assertEqual(self.collect()['settled_floor_seconds'],300);self.assertEqual((self.root/'independent_verification.json').read_bytes(),before)
  save(self.root/'main_quota_final.json',quota(50));proof.update(quota_final_sha256=sha(self.root/'main_quota_final.json'),reported_gpu_usage_seconds=50);save(self.root/'main_independent_verification.json',proof)
  with self.assertRaises(ReservationError):self.collect()
if __name__=='__main__':unittest.main()
