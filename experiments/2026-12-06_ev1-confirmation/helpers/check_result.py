"""依存なし。原スコア・両陣営制限を再計算し、失敗を成功へ加算しない。"""
import json,math,sys
from pathlib import Path

def check(dest,card):
 dest=Path(dest);r=json.loads((dest/'0/validation_results.json').read_text());m=json.loads((dest/'metrics.json').read_text())
 log=(dest/'match.log').read_text()
 if any(x in log for x in ('TimeOut','Traceback (most recent call last)','MemoryLimitExceed')):raise ValueError('match error/timeout')
 assert r['status']=='success' and r['own']==card['color'] and len(r['details'])==1
 assert r['win']+r['loss']+r['draw']==1
 detail,=r['details'].values();assert not any(detail.get(k) for k in ('error','red_error_message','blue_error_message'))
 d=detail['diagnostics'];assert d['distribution_version']=='1.2.0' and d['score_basis']=='hit_events/all_fighters_remaining_missiles'
 assert math.isfinite(d['spent_time']) and d['spent_time']>=0
 bonus=.1*min(1,max(0,2-d['spent_time']/900));assert math.isclose(bonus,d['time_bonus'],abs_tol=1e-14)
 for color in ['Red','Blue']:
  hit,shot=d['hit_counts'][color],d['launched_missiles'][color]
  assert type(hit) is int and type(shot) is int and hit>=0 and shot>=0
  assert d['hit_rates'][color]==(hit/shot if shot else 0.)
  assert math.isfinite(detail['scores'][color]);ts=m['team_action_seconds'][color]
  assert ts and all(math.isfinite(t) and 0<=t<3 for t in ts)
  assert 0<=m['creation_plus_first_action'][color]<3
 assert math.isclose(sum(detail['scores'].values()),1,abs_tol=1e-14)
 if r['draw']:assert detail['scores']=={'Red':.5,'Blue':.5}
 else:
  winner=card['color'] if r['win'] else ('Blue' if card['color']=='Red' else 'Red')
  assert detail['endReason'] in ('PENALTY','ELIMINATION')
  assert math.isclose(detail['scores'][winner],.6+.3*d['hit_rates'][winner]+bonus,abs_tol=1e-14)
 assert m['seed']==card['seed'] and m['distribution_version']=='1.2.0' and m['python_version'][:2]==[3,10]
 assert m['includes_first_model_load'] and not m['model_warmup'] and len(m['cpu_affinity'])<=4
 assert 0<m['peak_rss_bytes']<7.5*1024**3
 return dict(status='passed',card=card,scores=detail['scores'],end_reason=detail['endReason'],peak_rss_bytes=m['peak_rss_bytes'],max_action_seconds={c:max(v) for c,v in m['team_action_seconds'].items()},creation_plus_first_action=m['creation_plus_first_action'])
if __name__=='__main__':
 dest,card,out=map(Path,sys.argv[1:]);out.write_text(json.dumps(check(dest,json.loads(card.read_text())),indent=2)+'\n')
