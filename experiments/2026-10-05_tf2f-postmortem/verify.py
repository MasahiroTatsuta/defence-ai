"""Independent CSV arithmetic, source-byte checks, and offline review behavior."""
from collections import Counter
from pathlib import Path
import csv
import hashlib
import json
import math
import re
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
read=lambda name:json.loads((HERE/name).read_text())
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def csv_read(name):
    with (HERE/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))


def main():
    analysis=read('analysis.json');inputs=read('input_details.json')
    pairs=csv_read('pairs.csv');events=csv_read('changed_events.csv');commands=csv_read('fire_commands.csv');launches=csv_read('launches.csv')
    assert len(pairs)==80 and len({(p['seed'],p['color'],p['opponent']) for p in pairs})==80
    counts=Counter('up' if float(p['score_delta'])>0 else 'down' if float(p['score_delta'])<0 else 'same' for p in pairs)
    assert counts=={k:analysis['totals'][k] for k in ('up','down','same')}
    assert len(events)==sum(int(p['changed_actions']) for p in pairs)==171
    assert sum(int(p['missile_delta']) for p in pairs)==31
    assert sum(int(p['channel_changes']) for p in pairs)==170
    assert all(int(e['received_same_chosen'])==int(e['team_same_target_physical'])==0 for e in events)
    for pair in pairs:
        for mode,prefix in [('A','a'),('TF2F','b')]:
            assert sum(l['pair_id']==pair['pair_id'] and l['variant']==mode for l in launches)==int(pair[prefix+'_missiles'])
            assert sum(c['pair_id']==pair['pair_id'] and c['variant']==mode for c in commands)==int(pair[prefix+'_fire_commands'])
    assert Counter(c['variant'] for c in commands)==dict(A=907,TF2F=943)
    assert Counter(l['variant'] for l in launches)==dict(A=783,TF2F=814)
    assert all(l['target'] for l in launches)
    formal=json.loads((ROOT/'experiments/2026-10-05_tf2f-final-recovery/verification.json').read_text())['aggregate']['statistics']
    stats={}
    for opponent in ('H4','BenchMark'):
        by_seed={}
        for p in pairs:
            if p['opponent']==opponent:by_seed.setdefault(p['seed'],[]).append(float(p['score_delta']))
        assert len(by_seed)==20 and all(len(ds)==2 for ds in by_seed.values())
        ds=[sum(v)/2 for v in by_seed.values()];mean=sum(ds)/20;se=math.sqrt(sum((d-mean)**2 for d in ds)/(19*20))
        assert math.isclose(mean,formal[opponent]['paired_difference'],abs_tol=1e-14)
        assert math.isclose(se,formal[opponent]['paired_se'],abs_tol=1e-14)
        stats[opponent]=dict(difference=mean,se=se,difference_in_se=mean/se)
    features=Counter()
    for d in inputs['detailed_next_inputs']:
        actual=[i for i,(x,y) in enumerate(zip(d['A_parent'],d['TF2F_parent'])) if x!=y]
        assert actual==d['parent_changed_indices'];features.update(actual)
        assert d['A_parent'][3:9]==d['TF2F_parent'][3:9]
        if actual:assert actual==[17] and d['A_parent'][17]-d['TF2F_parent'][17]==1
    assert features=={int(k):v for k,v in inputs['feature_difference_counts'].items()}=={17:27}
    assert len(inputs['detailed_next_inputs'])==72 and len(inputs['unobserved_next_actors'])==1
    assert inputs['unobserved_next_actors'][0]['pair_id']==72
    for mode in ('A','TF2F'):
        assert any(l['pair_id']==72 and l['variant']==mode and l['asset']=='Blue/BlueF2' and l['time_s']==204 for l in inputs['losses'])
    sources={}
    for filename,implementation in [('source_verification.json','analyze.py'),('input_sources.json','input_details.py')]:
        proof=read(filename)
        for relative,v in proof['files'].items():
            f=ROOT/relative;assert f.stat().st_size==v['bytes'] and sha(f)==v['sha256'],relative
        assert sha(HERE/implementation)==proof['implementation_sha256'];sources[filename]=len(proof['files'])
    campaign=json.loads((ROOT/'experiments/2026-10-05_tf2-feedback-channel-retry/campaign.json').read_text())
    core=ROOT/'experiments/2026-10-02_target-fallback-implementation/recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798/helpers/fallback_core.py'
    assert sha(core)==campaign['core_helper_sha256']['fallback_core.py']
    html=(HERE/'review.html').read_text();payload=re.search(r'<script id="review-data" type="application/json">(.*?)</script>',html,re.S).group(1)
    assert json.loads(payload)==dict(pairs=analysis['pairs'],events=analysis['events'])
    js=re.findall(r'<script>(.*?)</script>',html,re.S)[0]
    harness=r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');const elements={};
for(const id of ['review-data','opponent','outcome','changed','parent','reset','count','pairs','plot','detail'])
elements[id]={textContent:id==='review-data'?fs.readFileSync(process.argv[3],'utf8'):'',innerHTML:'',value:'all',addEventListener(){}};
const context={document:{getElementById:id=>elements[id],querySelectorAll:()=>[]}};
vm.createContext(context);vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),context);
assert(elements.count.textContent.startsWith('80対'));
elements.opponent.value='H4';elements.outcome.value='down';context.render();assert(elements.count.textContent.startsWith('15対'));
elements.reset.onclick();elements.parent.value='yes';context.render();assert(elements.count.textContent.startsWith('26対'));
elements.parent.value='unknown';context.render();assert(elements.count.textContent.startsWith('1対'));
elements.parent.value='unchanged';context.render();assert(elements.count.textContent.startsWith('9対'));
elements.reset.onclick();context.choose(67);assert(elements.detail.innerHTML.includes('26100526'));assert(elements.detail.innerHTML.includes('Red/RedF1'));
context.choose(72);assert(elements.detail.innerHTML.includes('比較できた変更機 0機'));
console.log('JS syntax/filter/reset/pair detail: passed');
'''
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp);(d/'review.js').write_text(js);(d/'data.json').write_text(payload);(d/'verify.cjs').write_text(harness)
        subprocess.run(['node','--check',str(d/'review.js')],check=True,capture_output=True,text=True)
        result=subprocess.run(['node',str(d/'verify.cjs'),str(d/'review.js'),str(d/'data.json')],check=True,capture_output=True,text=True)
    verification=dict(status='passed',all_pairs=80,events=171,independent_seed_arithmetic=stats,
        consumed_source_counts=sources,parent_feature17_differences=27,new_matches=0,performance_samples_added=0,
        ui=dict(javascript_syntax='passed',embedded_data='passed',filter_reset_selection='passed',actual_browser_rendering='not_checked'),
        local_nn_simulator_started=False,artifact_sha256={n:sha(HERE/n) for n in ('analyze.py','input_details.py','build_review.py','analysis.json',
        'input_details.json','pairs.csv','changed_events.csv','fire_commands.csv','launches.csv','losses.csv','review.html','source_verification.json','input_sources.json')})
    (HERE/'verification.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(json.dumps(verification,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
