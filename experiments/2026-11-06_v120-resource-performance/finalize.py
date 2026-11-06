"""全原票の再SHA照合→固定seed統計。資源得点・旧新版標本を混ぜない。"""
from datetime import datetime,timezone
from common import HERE,ROOT,read,save,sha,stamp
from prepare import PARENT,DESIGN
import ledger

def close_phase(phase):
 jobs=[j for j in read(HERE/'plan.json')['jobs'] if j['phase']==phase];rows=[];references=[]
 for j in jobs:
  report=read(HERE/(j['id']+'_completion.json'));assert report['status']=='all_raw_independently_verified' and report['verified_matches']==len(j['cards'])
  matches=[p for p in (HERE/'runs').glob('*_'+j['id']) if (p/'completion.json').exists() and read(p/'completion.json')['kernel_ref']==report['kernel_ref']];assert len(matches)==1
  attempt=matches[0];arc=attempt/'job01/recovered';inv=read(arc/'inventory.json')
  assert set(inv)=={str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p!=arc/'inventory.json'}
  for n,pin in inv.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
  rows.extend(report['verified_rows']);references.append(dict(job_id=j['id'],kernel_ref=report['kernel_ref'],completion_sha256=sha(HERE/(j['id']+'_completion.json')),inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inv),raw_bytes=sum(v['bytes'] for v in inv.values())))
 assert len(rows)==(30 if phase=='resource' else 240) and len({r['card_id'] for r in rows})==len(rows)
 save(HERE/(phase+'_verified_rows.json'),rows)
 save(HERE/(phase+'_completion.json'),dict(status='all_phase_raw_recovered_verified',phase=phase,verified_matches=len(rows),error_matches_accepted=0,performance_samples_added=len(rows) if phase=='exploration' else 0,at=stamp(),jobs=references,rows_sha256=sha(HERE/(phase+'_verified_rows.json'))))

def finalize():
 from selection_gate import evaluate_phase
 for phase in ('resource','exploration'):assert read(HERE/(phase+'_completion.json'))['status']=='all_phase_raw_recovered_verified'
 rows=read(HERE/'exploration_verified_rows.json');cards=read(DESIGN/'cards.json');result=evaluate_phase(rows,cards,'exploration')
 save(HERE/'exploration_selection.json',result)
 selected=result['selected_for_independent_confirmation'];binding=read(PARENT/'source_manifest.json')['spec']['bindings']['weights'][selected or 'R0']
 save(HERE/'selection_freeze.json',dict(status='candidate_locked_for_independent_confirmation' if selected else 'keep_R0',at=stamp(),candidate=selected,weights_binding=binding,selection_sha256=sha(HERE/'exploration_selection.json'),rows_sha256=sha(HERE/'exploration_verified_rows.json'),cards_sha256=sha(DESIGN/'cards.json'),candidate_switch_after_confirmation_forbidden=True,confirmation_matches_started=0,performance_improvement_confirmed=False,competition_submission=False))
 all_versions=[]
 for a in sorted((HERE/'runs').glob('*')):
  if not (a/'job01/post_once.lock').exists():continue
  inv=read(a/'job01/recovered/inventory.json')
  assert (a/'failure.json').exists() or (a/'completion.json').exists()
  for n,pin in inv.items():assert sha(a/'job01/recovered'/n)==pin['sha256']
  all_versions.append(dict(attempt=a.name,inventory_sha256=sha(a/'job01/recovered/inventory.json'),raw_files=len(inv),raw_bytes=sum(x['bytes'] for x in inv.values())))
 state=ledger.snapshot()
 save(HERE/'completion.json',dict(status='resource30_and_exploration240_all_recovered_verified',at=stamp(),resource_matches=30,exploration_matches=240,performance_samples_added=240,all_versions=all_versions,
  resource_completion_sha256=sha(HERE/'resource_completion.json'),resource_reforecast_sha256=sha(HERE/'resource_reforecast.json'),exploration_completion_sha256=sha(HERE/'exploration_completion.json'),selection_sha256=sha(HERE/'exploration_selection.json'),selection_freeze_sha256=sha(HERE/'selection_freeze.json'),retention=state,new_GPU_seconds=0,selected=selected,confirmation_started=False,current_submission_unchanged=True))
