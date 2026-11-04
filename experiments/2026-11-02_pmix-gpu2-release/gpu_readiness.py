"""GPU初回POSTに必要な固定物を読取専用で点検。許可・POSTは行わない。"""
import json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];LIVE=H.parent/'2026-11-02_pmix-live-backend'
sys.path.insert(0,str(H));from run_gates import source_artifacts,sha
def read(p):return json.loads(p.read_bytes())
def check():
 lock=H/'source497_template_binding_v4.json';ref=H/'source_input_reference.json';gate=LIVE/'runs/source_input_defence-ai497/source_gate.json'
 plan={'source_generation':'source497_v4','source_lock_sha256':sha(lock),'source_reference_sha256':sha(ref)}
 source_artifacts(plan);binding=read(lock);proof=read(gate)
 source_ok=(sha(gate)==binding['source_gate_sha256'] and proof['status']=='all_source_api_outputs_verified' and proof['kernel_ref']==binding['source_ref'] and proof['source_archive_sha256']==binding['source_archive_sha256'])
 templates={}
 for role,pin in binding['notebook_sha256_by_role'].items():
  p=H/f'notebook_{role}_source497_v4.ipynb';nb=read(p);first=nb['cells'][0]['source']
  templates[role]=sha(p)==pin and "rglob('pmix_sources.zip')" in first and 'UNBOUND TEMPLATE' in first and "clock_path=verify_dir/'offset_clock.py'" in nb['cells'][3]['source']
 pending=[]
 for slug in ('defence-ai494','defence-ai495'):
  p=LIVE/f'runs/source_{slug}/watch_state.json';row=read(p) if p.exists() else {}
  if row.get('remote_status') not in ('complete','error','cancelAcknowledged') or row.get('all_api_recovered') is not True:pending.append(slug)
 approval=LIVE/'approval.json';budget=LIVE/'budget.json';release=LIVE/'release.json';seed=LIVE/'seed_binding.json'
 a=read(approval) if approval.exists() else {};b=read(budget) if budget.exists() else {}
 checks={'source497_verified':source_ok,'four_guarded_templates_frozen':len(templates)==4 and all(templates.values()),'old_attempts_terminal_and_recovered':not pending,'gpu_cap_22h_approved':a.get('approved') is True and a.get('cap_seconds')==79200,'retention_16gib_approved':b.get('approved') is True and b.get('retention_cap_bytes')==16*1024**3,'seed_binding_present':seed.is_file(),'release_binding_present':release.is_file(),'initial_pair_real_integration_verified':False}
 return {'status':'ready_for_fresh_preflight' if all(checks.values()) else 'blocked','checks':checks,'unresolved_attempts':pending,'gpu_post_performed':False,'note':'Even all true requires fresh API quota, slots, input version and reservations before POST.'}
if __name__=='__main__':print(json.dumps(check(),ensure_ascii=False,indent=2))
