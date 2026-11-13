"""完了した全seed監査のsnapshotを再SHAし、変動する旧監視JSONだけ再解析する。"""
import gzip,json
from common import HERE,ROOT,read,save,sha,stamp
from seed_audit import configured

def main():
 assert not (HERE/'seed_prePOST_closure.json').exists()
 audit=json.loads(gzip.decompress((HERE/'seed_audit.json.gz').read_bytes()));assert audit['status']=='passed'
 supplement=read(HERE/'seed_range_supplement.json');assert supplement['status']=='passed'
 seeds={n for xs in read(HERE/'seed_binding.json')['reserved_ranges'].values() for n in xs}
 allowed={
 'experiments/2026-11-02_pmix-live-backend/'+s for s in ('api_rate.json','detached_monitor_state.json',
 'runs/source_defence-ai494/response_watch/state.json','runs/source_defence-ai494/watch_state.json',
 'runs/source_defence-ai495/response_watch/state.json','runs/source_defence-ai495/watch_state.json')}
 changed=[];pins={}
 for name,pin in audit['source_files_sha256'].items():
  p=ROOT/name;now=sha(p)
  if now!=pin:
   assert name in allowed,('immutable audit source changed; new full audit required',name)
   hits=[];configured(read(p),lambda a,b,w:hits.extend(n for n in seeds if a<=n<=b));assert not hits,(name,hits)
   changed.append(name);pins[name]=now
 report=dict(status='passed',at=stamp(),sources_rehashed=len(audit['source_files_sha256']),archive_members_bound=len(audit['archive_members_sha256']),
  operational_JSON_changes_reparsed=changed,operational_JSON_SHA256=pins,audit_sha256=sha(HERE/'seed_audit.json.gz'),range_supplement_sha256=sha(HERE/'seed_range_supplement.json'),seeds=sorted(seeds),old_reservations_unchanged=True)
 save(HERE/'seed_prePOST_closure.json',report)
 old=read(HERE/'seed_binding.json');save(HERE/'seed_binding_before_closure.json',old);save(HERE/'seed_binding.json',dict(old,prePOST_closure_sha256=sha(HERE/'seed_prePOST_closure.json')))
 parent=ROOT/'experiments/2026-11-13_mission-switch-design';cards=read(parent/'cards.json');jobs=read(parent/'jobs.json')
 mapping={}
 for phase,prefix in [('native','N'),('resource','R'),('exploration','E'),('confirmation','C'),('actual_zip','Z')]:
  for i,seed in enumerate(old['reserved_ranges'][phase]):mapping[prefix+str(i)]=seed
 assert len(mapping)==85
 for c in cards:c['seed']=mapping[c['seed_slot']]
 save(HERE/'cards.json',cards);save(HERE/'prepared_jobs.json',dict(status='unreleased',jobs=jobs,slot_to_seed=mapping,
  reason='native/resource require qualified Source and fresh execution release; 67h full pipeline does not fit original deadline'))
 print(dict(status='passed',files=report['sources_rehashed'],members=report['archive_members_bound'],seeds=len(seeds),changed_operational=len(changed)),flush=True)

if __name__=='__main__':main()
