"""CPUカードを学習結果/CPU得点より前に固定。実seedは既存台帳との照合後に束縛。"""
import ast,csv,gzip,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
SEEDS=dict(resource=list(range(27820000,27820010)),exploration=list(range(27821000,27821020)),confirmation=list(range(27822000,27822045)),zip=list(range(27823000,27823007)))
PERMS=[('R0','Ctrain','Pmix'),('Ctrain','Pmix','R0'),('Pmix','R0','Ctrain'),('Pmix','Ctrain','R0'),('Ctrain','R0','Pmix'),('R0','Pmix','Ctrain')]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def audit():
 proposed={s for values in SEEDS.values() for s in values};known=set();intervals=[];pins={};authorized={}
 candidate_path=ROOT/"experiments/2026-11-02_pmix-gpu2-release/seed_preflight_candidate.json"
 candidate=json.loads(candidate_path.read_bytes())
 expected={k:[values[0],values[-1]] for k,values in SEEDS.items()}
 if any(candidate["expected_ranges"][0][k]!=v for k,v in expected.items()):raise ValueError("reserved Pmix CPU ranges differ")
 for name in ("experiments/2026-11-02_pmix-gpu2-release/seed_preflight_candidate.json","experiments/2026-11-02_pmix-live-backend/seed_binding.json"):
  authorized[name]=sha(ROOT/name)
 names=subprocess.check_output(['rg','--files','experiments','-g','metrics.json','-g','card.json','-g','cards.csv','-g','*spec*.json','-g','*plan*.json','-g','*seed*.json','-g','job.json','-g','campaign.json','-g','config.json'],cwd=ROOT,text=True).splitlines()
 def visit(v):
  if isinstance(v,dict):
   for k,x in v.items():
    if 'seed' in k.lower():
     if type(x) is int:known.add(x)
     elif isinstance(x,list):known.update(y for y in x if type(y) is int)
    visit(x)
   if type(v.get('seed')) is int and type(v.get('max_issued')) is int:intervals.append((v['seed'],v['seed']+v['max_issued']-1))
   if type(v.get('scenario_seed_first')) is int and type(v.get('scenario_seed_last')) is int:intervals.append((v['scenario_seed_first'],v['scenario_seed_last']))
   for k in ('training_ranges','known_training_ranges'):
    for pair in v.get(k,[]):
     if isinstance(pair,list) and len(pair)==2 and all(type(x) is int for x in pair):intervals.append(tuple(pair))
  elif isinstance(v,list):
   for x in v:visit(x)
 for name in sorted(names):
  p=ROOT/name
  if HERE in p.parents:continue
  pins[name]=sha(p)
  if name in authorized:continue
  if p.suffix=='.csv':
   for r in csv.DictReader(p.open()):
    if r.get('seed'):known.add(int(r['seed']))
  else:visit(json.loads(p.read_bytes()))
 collision=sorted(s for s in proposed if s in known or any(a<=s<=b for a,b in intervals))
 assert not collision,collision
 report=dict(status='no_known_seed_collision_before_cpu_binding',scanned_files=len(pins),known_explicit_seeds=len(known),proposed=SEEDS,collision=collision,
  source_files_sha256=pins,intentional_reserved_declaration_sha256=authorized,known_training_ranges=sorted(set(intervals)),unknown_random_training_history_not_guaranteed=True,cpp_rng_internal_state_captured=False)
 with gzip.open(HERE/'seed_audit.json.gz','wt') as f:json.dump(report,f,separators=(',',':'))
 return report

def main():
 if (HERE/'cards.json').exists():raise FileExistsError('frozen CPU cards must not be regenerated')
 report=audit();cards=[];jobs=[]
 def group(phase,stage,op,color,seed,slot,offset):
  order=PERMS[(3 if (slot//3)%2 else 0)+offset%3]
  pair=f'PMIX_{phase}_{stage}_{seed}_{op}_{color}'
  return [dict(route='Pmix',phase=phase,stage=stage,seed=seed,seed_slot=slot,opponent=op,color=color,variant=v,position=i+1,pair_id=pair,block_id=pair,card_id=pair+'_'+v,measurement='baseline') for i,v in enumerate(order)]
 def batch(phase,stage,groups):
  batches=[groups[:1]]+[groups[i:i+4] for i in range(1,len(groups),4)]
  first=None
  for i,gs in enumerate(batches,1):
   name=f'{phase}_{stage}_{i:03d}';first=first or name
   rows=[dict(c,job_id=name) for g in gs for c in g];cards.extend(rows)
   jobs.append(dict(id=name,phase=phase,stage=stage,kind=stage if phase!='resource' else 'resource',groups=gs,cards=rows,matches=len(rows),first_full_block=i==1,requires=[] if i==1 else [first]))
 groups=[]
 for oi,op in enumerate(('H4','C0','A25','B26','BenchMark')):
  for ci,color in enumerate(('Red','Blue')):
   slot=oi*2+ci;groups.append(group('resource','resource',op,color,SEEDS['resource'][slot],slot,oi+ci+slot))
 batch('resource','resource',groups)
 for phase,guard_n in (('exploration',20),('confirmation',45)):
  for stage,ops in (('main',('B26',)),('guard',('A25',))):
   groups=[]
   for oi,op in enumerate(ops):
    values=SEEDS[phase] if stage=='main' else SEEDS[phase][:guard_n]
    for i,seed in enumerate(values):
     for ci,color in enumerate(('Red','Blue')):groups.append(group(phase,stage,op,color,seed,i,i+oi+ci))
   batch(phase,stage,groups)
 assert len(cards)==810 and len({c['card_id'] for c in cards})==810
 assert [sum(c['phase']==phase for c in cards) for phase in ('resource','exploration','confirmation')]==[30,240,540]
 assert all(j['matches']<=12 and j['matches']%3==0 for j in jobs)
 save(HERE/'cards.json',cards);save(HERE/'jobs.json',jobs)
 save(HERE/'training_seed_supplement.json',dict(status='inherited_reserved_pmix_cpu_seeds',proposed=SEEDS,seed_audit_sha256=sha(HERE/'seed_audit.json.gz')))
 save(HERE/'protocol.json',dict(status='cpu_cards_bound_weights_not_yet_bound',arms=['R0','Ctrain','Pmix'],performance_cases=780,
  resource_cases=30,exploration_cases=240,confirmation_cases=540,required_contrasts=['Pmix-Ctrain','Pmix-R0'],
  primary_opponents=['B26'],guard_opponents=['A25'],mean_positive_seed_se_min=2,one_sided_p_max=.025,
  guard='A25 also requires both positive 2SE and one-sided p025; no opponent/color negative 2SE',exploration_confirmation_pooled=False,
  first_complete_three_arm_block_before_remaining=True,resource_stage_cap_hours=12,exploration_cap_hours=30,confirmation_cap_hours=60,
  cpu=4,max_parallel=3,max_cases_per_job=12,official_action_seconds=3.0,memory_gib=7.5,warmup=False,internet=False,
  final_actual_zip_cases=7,zip_size_bytes_max=64000000,selection='Pmix only after all fixed gates and actual ZIP7; otherwise frozen R0',
  seed_audit_sha256=sha(HERE/'seed_audit.json.gz'),cards_sha256=sha(HERE/'cards.json'),jobs_sha256=sha(HERE/'jobs.json'),known_opponents_not_unseen_population=True))
 print(dict(cards=len(cards),jobs=len(jobs),seed_audit_files=report['scanned_files'],known_seeds=report['known_explicit_seeds']))

if __name__=='__main__':main()
