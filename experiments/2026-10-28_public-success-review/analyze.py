"""今回の公開原票だけを記述集計。異なる相手/履歴を対応比較・独立標本へ変換しない。"""
import hashlib,json,statistics
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;PINS={}
def raw(p):
 p=ROOT/p;b=p.read_bytes();PINS[str(p.relative_to(ROOT))]=dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest());return b
def read(p):return json.loads(raw(p))
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def main():
 prior=read('experiments/2026-10-28_public-ready28-rcap/summary.json');groups={}
 for source in prior['sources']:
  data=raw('experiments/2026-10-28_public-ready28-rcap/'+source['saved']);assert hashlib.sha256(data).hexdigest()==source['sha256']
  rows=json.loads(data)[1:];assert len(rows)==10 and all(r['detail']['error'] is False for r in rows)
  win=[r['detail']['scores'][r['own']] for r in rows if r['result']=='Win'];loss=[r['detail']['scores'][r['own']] for r in rows if r['result']=='Lose'];scores=[r['detail']['scores'][r['own']] for r in rows]
  groups[source['agent']]=dict(details=10,wins=len(win),losses=len(loss),mean=statistics.mean(scores),descriptive_se=statistics.stdev(scores)/10**.5,winning_mean=statistics.mean(win),losing_mean=statistics.mean(loss),loss_survivor_counts=dict(Counter(int(r['detail']['numAlives'][r['own']]) for r in rows if r['result']=='Lose')),win_all_five_alive=sum(r['result']=='Win' and r['detail']['numAlives'][r['own']]==5 for r in rows),sides={t:dict(Counter(r['result'] for r in rows if r['own']==t)) for t in ['Red','Blue']})
 a,b=groups['R0_ready'],groups['Rcap'];gap=a['mean']-b['mean']
 rate=(a['wins']/10-b['wins']/10)*((a['winning_mean']+b['winning_mean'])-(a['losing_mean']+b['losing_mean']))/2
 conditional=(a['wins']/10+b['wins']/10)/2*(a['winning_mean']-b['winning_mean'])+(a['losses']/10+b['losses']/10)/2*(a['losing_mean']-b['losing_mean'])
 assert abs(gap-rate-conditional)<1e-14
 # 固定Rcap比較は別の20seed80カードとして再集計し、公開20明細とは合算しない。
 fixed=read('experiments/2026-10-24_rcap-performance-exploration/verified_rows_all.json');main_rows=[r for r in fixed if r['stage']=='main'];assert len(main_rows)==80 and len({r['card_id'] for r in main_rows})==80 and all(r['verified'] and r['error'] is None for r in main_rows)
 keyed={(r['seed'],r['color'],r['variant']):r['score'] for r in main_rows};seeds=sorted({r['seed'] for r in main_rows});diff=[statistics.mean(keyed[s,c,'Rcap']-keyed[s,c,'F'] for c in ['Red','Blue']) for s in seeds];assert len(seeds)==20
 fixed_report=dict(seed_pairs=20,mean=statistics.mean(diff),se=statistics.stdev(diff)/20**.5)
 retro=read('experiments/2026-10-26_d1-inference-first/rcap_retrospective.json')
 extra=read('experiments/2026-10-21_r0-extra-rest/gates/extra.json');done=read('experiments/2026-10-21_r0-extra-rest/completion.json');assert done['verified_matches']==840 and extra['status']=='passed'
 confirmed=read('experiments/2026-10-21_r0-extra-rest/independent_rows.json');assert len(confirmed)==840 and len({r['card_id'] for r in confirmed})==840 and all(r['verified'] and r['error'] is None for r in confirmed)
 baseline={v:[r for r in confirmed if r['variant']==v] for v in ['C0','R0']};assert all(len(v)==420 for v in baseline.values())
 baseline_summary={v:dict(matches=len(rows),wins=sum(r['score']>.5 for r in rows),losses=sum(r['score']<.5 for r in rows),draws=sum(r['score']==.5 for r in rows)) for v,rows in baseline.items()}
 assert baseline_summary['R0']['losses']==99
 raw('experiments/2026-10-21_r0-extra-rest/result.md');raw('experiments/2026-10-22_r0-detail-rest/next_hypotheses.md');raw('src/fight.py')
 zips={n:hashlib.sha256(raw('submissions/'+n)).hexdigest() for n in ['learnerr0_e30_20261024_ready.zip','learnerr0_e30_20261027_ready.zip','learnerr0_e30_20261028_ready.zip']};assert len(set(zips.values()))==1
 report=dict(status='read_only_reanalysis_complete',at=datetime.now(timezone.utc).isoformat(),public_groups=groups,public_descriptive_decomposition=dict(mean_gap=gap,win_frequency_component=rate,conditional_score_component=conditional,win_frequency_fraction=rate/gap,causal=False,paired=False),illustrative_sensitivity=dict(one_loss_to_win_in_ten=(a['winning_mean']-a['losing_mean'])/10,raise_each_of_five_wins_by_002=5*.02/10,forecast=False,rating_conversion_known=False),fixed_rcap_comparison=fixed_report,rcap_shot_diagnostics=retro['summary'],fixed_r0_extra_gate=extra['estimates']['mixture'],fixed_r0_cases_already_completed=840,fixed_r0_records_recounted=baseline_summary,identical_ready_zip_sha256=zips,official_published_rating_algorithm_verified=False,new_performance_samples=0,new_training_or_native_or_post=0)
 save(HERE/'analysis.json',report);save(HERE/'source_manifest.json',PINS)
 print(json.dumps({k:report[k] for k in ['public_groups','public_descriptive_decomposition','illustrative_sensitivity','fixed_rcap_comparison']},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
