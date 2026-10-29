import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from kaggle_nb.gpu_reservation import assess,ReservationError
class Tests(unittest.TestCase):
 def setUp(self):
  self.base=dict(quotaRefreshTime='epoch',gpuQuota=dict(timeUsed=dict(seconds=0),timeReserved=dict(seconds=0),totalTimeAllowed=dict(seconds=108000)))
  self.q=copy.deepcopy(self.base);self.q['gpuQuota']['timeUsed']=dict(seconds=13338,nanos=334000000)
  self.ledger=dict(bookings=[],settled_floor_seconds=13338.334)
  self.approval=dict(schema='gpu-study-cap-approval-v1',scope='2026-10-27_o1-study',approved=True,cap_seconds=46800,user_instruction='GPU上限の変更と公開起動を実施')
 def r(self,**kwargs):return assess(self.ledger,self.base,self.q,new_lease_seconds=4500,future_seconds=26200,**kwargs)
 def test_default8h_still_rejects(self):self.assertFalse(self.r()['permitted'])
 def test_approved13h_keeps_old_spend_and_future(self):
  r=self.r(study_cap_seconds=46800,cap_approval=self.approval);self.assertTrue(r['permitted']);self.assertEqual(r['total_upper_bound_seconds'],44038.334)
 def test_unapproved_wrong_scope_or_amount_rejected(self):
  for k,v in [('approved',False),('scope','other'),('cap_seconds',72000),('user_instruction','')]:
   a=copy.deepcopy(self.approval);a[k]=v
   with self.assertRaises(ReservationError):self.r(study_cap_seconds=46800,cap_approval=a)
 def test_no_approval_and_bool_cap_rejected(self):
  with self.assertRaises(ReservationError):self.r(study_cap_seconds=46800)
  with self.assertRaises(ReservationError):self.r(study_cap_seconds=True)
 def test_pending_and_api_reserved_not_ignored(self):
  self.ledger['bookings']=[dict(key='x',gpu=True,state='acceptance_unknown',lease_seconds=4500)]
  self.assertFalse(self.r(study_cap_seconds=46800,cap_approval=self.approval)['permitted'])
if __name__=='__main__':unittest.main()
