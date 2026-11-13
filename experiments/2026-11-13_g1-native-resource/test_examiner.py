"""別計算の幾何/状態検査を、純粋な設計仕様216入力と状態列へ照合。"""
import itertools,math,sys
from common import HERE,save
sys.path.insert(0,str(HERE/'helpers'))
from g1_reference import Aircraft,MissionSwitch
from audit_final import Examiner,circular


def scene(t,distance,enemy,velocity,mws=False,ammo=4):
 friends=[dict(name='F'+str(i+1),p=[distance+20000*i,0.,-10000.],v=[300.,0.,0.],ammo=ammo if i==0 else 4) for i in range(4)]
 return dict(t=t,own='F1',friends=friends,escort=dict(name='E',p=[0.,0.,-10000.],v=[150.,0.,0.],ammo=0),enemies=[[enemy,[velocity,0.,0.]]],own_mws=mws)
def compare(ref,exam,s):
 def f(v):return Aircraft(v['name'],tuple(v['p']),tuple(v['v']),v['ammo'])
 expected=ref.step(s['t'],s['own'],[f(x) for x in s['friends']],f(s['escort']),s['enemies'],s['own_mws']);mode,guard,bearing=exam.evaluate(s)
 assert (mode,guard)==(expected['mode'],expected['guard'])
 if bearing is not None:assert circular(bearing,expected['bearing'])<2e-10

def main():
 count=0
 for d,v,offset,own,mws,sign in itertools.product((20000.,60000.,100000.),(-600.,0.,600.),(-40000.,0.,40000.),(5000.,70000.),(False,True),(-1.,1.)):
  compare(MissionSwitch(),Examiner(),scene(0,own,[sign*d,offset,-10000.],v,mws));count+=1
 ref=MissionSwitch();exam=Examiner()
 sequence=[scene(0,10000,[20000.,0.,-10000.],-300),scene(3,10000,[100000.,0.,-10000.],300),scene(18,10000,[100000.,0.,-10000.],300),scene(21,70000,[20000.,0.,-10000.],-300),scene(24,50000,[20000.,0.,-10000.],-300,True),scene(27,50000,[20000.,0.,-10000.],-300),scene(30,40000,[20000.,0.,-10000.],-300),scene(33,10000,[20000.,0.,-10000.],-300,False,0)]
 for s in sequence:compare(ref,exam,s)
 assert count==216
 save(HERE/'examiner_checks.json',dict(status='passed',separate_geometry_cases=216,state_sequence_steps=len(sequence),source_algorithm_imported_by_examiner=False,local_ML_or_ASRC=False))
 print(dict(status='passed',cases=count,state_steps=len(sequence)))

if __name__=='__main__':main()
