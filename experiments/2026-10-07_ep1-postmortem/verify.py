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
    assert sum(int(p['changed_actions'])>0 for p in pairs)==49
    stats={}
    for opponent in ('H4','BenchMark'):
        by_seed={}
        for p in pairs:
            if p['opponent']==opponent:by_seed.setdefault(p['seed'],[]).append(p)
        assert len(by_seed)==20
        diffs=[]
        for ps in by_seed.values():
            assert len(ps)==2 and {p['color'] for p in ps}=={'Red','Blue'}
            diffs.append(sum(float(p['EP1_score'])-float(p['A_score']) for p in ps)/2)
        mean=statistics.mean(diffs);se=statistics.stdev(diffs)/math.sqrt(20)
        assert math.isclose(mean,a['formal_statistics'][opponent]['paired_difference'],abs_tol=1e-14)
        assert math.isclose(se,a['formal_statistics'][opponent]['paired_se'],abs_tol=1e-14)
        stats[opponent]=dict(mean=mean,se=se,difference_in_se=mean/se)
    indexed={(int(e['seed']),e['color'],e['opponent'],float(e['time_s']),e['asset']):e for e in events}
    assert len(indexed)==112
    checked=set()
    # Re-read every performance EP1 stream. Do not import the analysis geometry function.
    for n in proof['files']:
        if not n.endswith('/ep1.jsonl.gz') or not n.endswith('_EP1/ep1.jsonl.gz'):continue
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
    assert sum(float(e['escort_range_rate_mps'])>=0 for e in events)==27==a['event_totals']['chosen_not_closing']
    assert sum(float(e['original_range_rate_mps'])<0<=float(e['escort_range_rate_mps']) for e in events)==10
    assert sum(e['A_escort_alive']=='False' and e['EP1_escort_alive']=='True' for e in pairs)==5
    assert sum(e['A_escort_alive']=='True' and e['EP1_escort_alive']=='False' for e in pairs)==3
    for mode in ('A','EP1'):
        assert sum(l['variant']==mode for l in launches)==a['command_totals'][mode]['launches']
        assert sum(c['variant']==mode for c in commands)==a['command_totals'][mode]['commands']
        assert sum(int(p[mode+'_missiles']) for p in pairs)==sum(l['variant']==mode for l in launches)
    assert len(losses)>0 and a['fixed_selection']=='no_candidate_selected' and a['performance_samples_added']==0
    html=(HERE/'review.html').read_text()
    payload=re.search(r'<script id="review-data" type="application/json">(.*?)</script>',html,re.S).group(1)
    assert json.loads(payload)==dict(pairs=pairs,events=events)
    js=re.findall(r'<script>(.*?)</script>',html,re.S)[0]
    harness=r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert'),elements={};
for(const id of ['review-data','opponent','changed','outcome','reset','count','pairs','plot','detail'])elements[id]={value:'all',textContent:id==='review-data'?fs.readFileSync(process.argv[3],'utf8'):'',innerHTML:'',addEventListener(){}};
const ctx={document:{getElementById:id=>elements[id],querySelectorAll:()=>[]}};vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),ctx);
assert(elements.count.textContent==='80対 / 112標的変更（事後記述のみ）');
elements.opponent.value='H4';ctx.render();assert(elements.count.textContent==='40対 / 29標的変更（事後記述のみ）');
elements.reset.onclick();elements.changed.value='no';ctx.render();assert(elements.count.textContent.startsWith('31対 / 0'));
elements.reset.onclick();elements.outcome.value='up';ctx.render();assert(elements.count.textContent.startsWith('21対'));
elements.reset.onclick();elements.outcome.value='down';ctx.render();assert(elements.count.textContent.startsWith('17対'));
elements.reset.onclick();ctx.choose(0);assert(elements.detail.innerHTML.includes('26100610'));assert(elements.plot.innerHTML.includes('<svg'));
console.log('JS構文/相手/変更/スコア/リセット/個別表示合格');
'''
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp);(d/'review.js').write_text(js);(d/'data.json').write_text(payload);(d/'verify.cjs').write_text(harness)
        subprocess.run(['node',str(d/'verify.cjs'),str(d/'review.js'),str(d/'data.json')],check=True)
    result=dict(status='passed',consumed_sources=len(proof['files']),observed_geometry_cases_verified=112,
        complete_pairs=80,complete_matches=160,formal_statistics_unchanged=stats,
        sources_sha256=sha(HERE/'source_verification.json'),implementation_sha256=sha(Path(__file__)),
        files_sha256={n:sha(HERE/n) for n in ('analysis_plan.json','analysis.json','pairs.csv','changed_events.csv','fire_commands.csv','launches.csv','losses.csv','review.html','build_review.py')},
        new_matches=0,performance_samples_added=0,real_browser_render_verified=False,
        automatic_adoption=False,selection='no_candidate_selected')
    (HERE/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('全消費SHA/112観測幾何/80対統計/CSV/対話操作:合格',len(proof['files']))


if __name__=='__main__':main()
