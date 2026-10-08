"""Independent raw range-rate arithmetic, whole-source SHA and paired statistics."""
import csv
import gzip
import hashlib
import json
import math
import re
import statistics
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
def read(n): return json.loads((HERE/n).read_text())
def sha(f):
    h=hashlib.sha256()
    with f.open('rb') as s:
        for block in iter(lambda:s.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def csv_read(n):
    with (HERE/n).open() as f:return list(csv.DictReader(f))


def main():
    proof=read('source_verification.json'); a=read('analysis.json')
    assert sha(HERE/'analyze.py')==proof['implementation_sha256']
    for n,pin in proof['files'].items():
        f=ROOT/n; assert f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256'],n
    pairs,events,commands,launches,losses=[csv_read(n) for n in ('pairs.csv','changed_events.csv','fire_commands.csv','launches.csv','losses.csv')]
    assert len(pairs)==80 and len(events)==112
    assert sum(int(p['changed_actions'])>0 for p in pairs)==54
    stats={}
    for opponent in ('H4','BenchMark'):
        by_seed={}
        for p in pairs:
            if p['opponent']==opponent:by_seed.setdefault(p['seed'],[]).append(p)
        assert len(by_seed)==20
        diffs=[]
        for ps in by_seed.values():
            assert len(ps)==2 and {p['color'] for p in ps}=={'Red','Blue'}
            diffs.append(sum(float(p['EP2_score'])-float(p['A_score']) for p in ps)/2)
        mean=statistics.mean(diffs);se=statistics.stdev(diffs)/math.sqrt(20)
        assert math.isclose(mean,a['formal_statistics'][opponent]['paired_difference'],abs_tol=1e-14)
        assert math.isclose(se,a['formal_statistics'][opponent]['paired_se'],abs_tol=1e-14)
        stats[opponent]=dict(mean=mean,se=se,difference_in_se=mean/se)
    indexed={(int(e['seed']),e['color'],e['opponent'],float(e['time_s']),e['asset']):e for e in events}
    assert len(indexed)==112
    checked=set()
    # Re-read every performance EP2 stream. Do not import the analysis geometry function.
    for n in proof['files']:
        if not n.endswith('/ep2.jsonl.gz') or not n.endswith('_EP2/ep2.jsonl.gz'):continue
        folder=Path(n).parent.name; _,seed,color,opponent,mode=folder.split('_')
        with gzip.open(ROOT/n,'rt') as f:
            for line in f:
                r=json.loads(line)
                if not r['changed']:continue
                key=(int(seed),color,opponent,r['time'],r['asset']);e=indexed[key];checked.add(key)
                obs=r['observation'];escort=[v for v in obs['friends'].values() if v['initial_missiles']==0]
                assert len(escort)==1 and escort[0]['alive']
                for prefix,action in [('original_',r['raw_nn_action']),('',r['effective_deploy_action'])]:
                    track=obs['enemy_tracks'][action[0]['target']-1]
                    distance=math.dist(track['pos'],escort[0]['pos'])
                    product=math.fsum((track['pos'][i]-escort[0]['pos'][i])*(track['vel'][i]-escort[0]['vel'][i]) for i in range(3))
                    rate=product/distance
                    assert math.isclose(distance,float(e[prefix+'escort_distance_m']),rel_tol=1e-12)
                    key_rate='original_range_rate_mps' if prefix else 'escort_range_rate_mps'
                    assert math.isclose(rate,float(e[key_rate]),rel_tol=1e-12,abs_tol=1e-12)
    assert checked==set(indexed)
    assert sum(float(e['escort_range_rate_mps'])>=0 for e in events)==0==a['event_totals']['chosen_not_closing']
    assert sum(float(e['original_range_rate_mps'])<0<=float(e['escort_range_rate_mps']) for e in events)==a['event_totals']['original_closing_to_chosen_not_closing']
    assert sum(e['A_escort_alive']=='False' and e['EP2_escort_alive']=='True' for e in pairs)==a['totals']['escort_saved']
    assert sum(e['A_escort_alive']=='True' and e['EP2_escort_alive']=='False' for e in pairs)==a['totals']['escort_lost']
    for mode in ('A','EP2'):
        assert sum(l['variant']==mode for l in launches)==a['command_totals'][mode]['launches']
        assert sum(c['variant']==mode for c in commands)==a['command_totals'][mode]['commands']
        assert sum(int(p[mode+'_missiles']) for p in pairs)==sum(l['variant']==mode for l in launches)
    assert len(losses)>0 and a['fixed_selection']=='no_candidate_selected' and a['performance_samples_added']==0
    # Every accepted command is independently re-linked to the original raw gate stream.
    ci={(int(c['seed']),c['color'],c['opponent'],c['variant'],float(c['time_s']),c['asset']):c for c in commands}
    assert len(ci)==len(commands)
    verified_commands=set()
    for n in proof['files']:
        if not n.endswith('/fallback.jsonl.gz'):continue
        _,seed,color,opponent,mode=Path(n).parent.name.split('_')
        with gzip.open(ROOT/n,'rt') as f:
            for line in f:
                r=json.loads(line)
                if r['effective_gates'].get('fire_accepted') is not True:continue
                key=(int(seed),color,opponent,mode,r['time'],r['asset']); c=ci[key];verified_commands.add(key)
                eligible=[x for x in r['candidates'] if x['all_pass'] is True]
                lower=min(x['r_norm'] for x in eligible)
                target=r['effective_deploy_action'][0]['target']
                chosen=next(x for x in eligible if x['action_target']==target)
                original=next(x for x in eligible if x['selected'])
                assert lower==float(c['min_eligible_r_norm'])
                assert chosen['r_norm']==float(c['chosen_r_norm']) and original['r_norm']==float(c['original_r_norm'])
    assert verified_commands==set(ci)
    for metric,condition in {
        'raw_RNorm_increased':lambda e:float(e['chosen_r_norm'])>float(e['original_r_norm']),
        'raw_RNorm_decreased':lambda e:float(e['chosen_r_norm'])<float(e['original_r_norm']),
        'chosen_min_RNorm':lambda e:float(e['chosen_r_norm'])==float(e['min_eligible_r_norm']),
        'original_min_RNorm':lambda e:float(e['original_r_norm'])==float(e['min_eligible_r_norm']),
    }.items():assert sum(condition(e) for e in events)==a['event_totals'][metric]
    html=(HERE/'review.html').read_text()
    payload=re.search(r'<script id="review-data" type="application/json">(.*?)</script>',html,re.S).group(1)
    assert json.loads(payload)==dict(pairs=pairs,events=events)
    result=dict(status='passed',consumed_sources=len(proof['files']),observed_geometry_cases_verified=112,accepted_command_RNorm_cases_verified=len(verified_commands),
        complete_pairs=80,complete_matches=160,formal_statistics_unchanged=stats,
        sources_sha256=sha(HERE/'source_verification.json'),implementation_sha256=sha(Path(__file__)),
        files_sha256={n:sha(HERE/n) for n in ('analysis_plan.json','analysis.json','pairs.csv','changed_events.csv','fire_commands.csv','launches.csv','losses.csv','review.html','build_review.py')},
        new_matches=0,performance_samples_added=0,real_browser_render_verified=False,
        automatic_adoption=False,selection='no_candidate_selected')
    (HERE/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('全消費SHA/112観測幾何/80対統計/CSV/対話データ:合格',len(proof['files']))


if __name__=='__main__':main()
