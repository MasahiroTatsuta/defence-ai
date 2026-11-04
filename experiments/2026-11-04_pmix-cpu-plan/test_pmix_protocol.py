"""Pmix両相手の厳格採否と、独立2保存版からの候補生成を軽量検査。"""
import json,sys,tempfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
sys.path.insert(0,str(HERE/'implementation'))
from evaluate import evaluate,final_decision
from publish_candidates import generate
cards=read(HERE/'cards.json');assert len(cards)==810
reports=[]
for phase,n in (('exploration',20),('confirmation',45)):
 for stage,op in (('main','B26'),('guard','A25')):
  cases=[c for c in cards if c['phase']==phase and c['stage']==stage]
  assert len(cases)==n*2*3 and {c['opponent'] for c in cases}=={op} and len({c['seed'] for c in cases})==n
  rows=[dict(c,score=.7+.001*(c['seed']%3) if c['variant']=='Pmix' else .5,verified=True,error=None,score_contract='official-raw-terminal-score-v1',raw_result_sha256='a'*64) for c in cases]
  report=evaluate(rows,cards,'Pmix',phase,stage);assert report['status']=='passed';reports.append(report)
  if phase=='exploration' and stage=='guard':
   weak=[dict(r,score=.5+(.1 if r['seed']%2 else -.08)) if r['variant']=='Pmix' else r for r in rows]
   r=evaluate(weak,cards,'Pmix',phase,stage);assert r['status']=='not_passed' and any('2SE_and_one_sided' in x for x in r['failed_checks'])
assert final_decision(reports,'Pmix').startswith('statistical_candidate')
with tempfile.TemporaryDirectory() as tmp:
 tmp=Path(tmp);roots={};native={}
 for arm in ('Ctrain','Pmix'):
  root=tmp/arm;root.mkdir();weight=root/'selected.pth';weight.write_bytes(('synthetic-only-'+arm).encode());save(root/'native_verification.json',dict(status='passed',mode='main',arms={arm:dict(checkpoint=weight.name,checkpoint_sha256=sha(weight),strict_cpu_load=True)}));roots[arm]=root;native[arm]=sha(root/'native_verification.json')
 proof={'native_verification_sha256_by_arm':native,'kernel_refs_by_arm':{a:'fixture/'+a for a in roots}}
 result=generate(ROOT/'submissions/learnerr0_e30_20261028_ready.zip',roots,tmp/'publication',proof)
 for a in ('Ctrain','Pmix'):
  before=result['arms']['R0']['members_sha256'];after=result['arms'][a]['members_sha256'];assert {n for n in before if before[n]!=after[n]}=={'model.pth','checkpoint.json'}
 (roots['Pmix']/'selected.pth').write_bytes(b'tampered')
 try:generate(ROOT/'submissions/learnerr0_e30_20261028_ready.zip',roots,tmp/'bad',proof);raise AssertionError('changed checkpoint accepted')
 except ValueError:pass
print('Pmix protocol: both opponents need two positive 2SE/p025 contrasts; independent 20/45 seeds; two separate main reports bind theta-only ZIPs (synthetic)')
