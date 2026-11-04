"""CPU段階開始前に、事前固定したコードとカードのSHAを再確認。"""
from common import HERE,ROOT,read,sha

def verify():
 m=read(HERE/'preparation_manifest.json')
 if m['status']!='cpu_preparation_sealed_before_cpu_scores' or m['cpu_scores_used'] is not False:raise ValueError('CPU preparation was not sealed before scores')
 for group in ('code_sha256','data_sha256'):
  for name,pin in m[group].items():
   if sha(HERE/name)!=pin:raise ValueError('sealed CPU preparation changed: '+name)
 if sha(ROOT/'experiments/2026-11-02_pmix-live-backend/budget.json')!=m['parent_retention_budget_sha256']:raise ValueError('whole study budget changed')
 return m
if __name__=='__main__':print(verify()['status'])
