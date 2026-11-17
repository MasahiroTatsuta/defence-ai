"""verify.job_structure が plan の全20jobを通し、カードの欠け・差し替え・seed違い・相手違いを拒否することを確かめる。"""
import copy
from common import HERE,read
from verify import job_structure

def raises(job):
 try:job_structure(job)
 except (AssertionError,KeyError,IndexError):return True
 return False

def main():
 plan=read(HERE/'plan.json');assert all(job_structure(j) for j in plan['jobs'])
 j=plan['jobs'][7];bad=[]
 m=copy.deepcopy(j);m['cards'].pop();bad.append(m)
 m=copy.deepcopy(j);m['cards'][0]['seed']=m['seeds']['u'];bad.append(m)
 m=copy.deepcopy(j);m['cards'][25]['opponent']='B26';bad.append(m)
 m=copy.deepcopy(j);m['cards'][25]['seed']=m['seeds']['s'] if m['cards'][25]['seed']==m['seeds']['u'] else m['seeds']['u'];bad.append(m)
 m=copy.deepcopy(j);m['cards'][3]['variant']='S1a';bad.append(m)
 m=copy.deepcopy(j);m['seeds']['u']=28092001;bad.append(m)
 m=copy.deepcopy(j);m['index']=8;bad.append(m)
 m=copy.deepcopy(j);m['cards'][1]['mode']='measured';bad.append(m)
 m=copy.deepcopy(j);m['cards'][30]['block']='G';bad.append(m)
 assert all(raises(x) for x in bad)
 print('structure test passed: 20 plan jobs accepted; %d mutations rejected'%len(bad))
if __name__=='__main__':main()
