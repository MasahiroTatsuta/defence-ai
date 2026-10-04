"""Independent arithmetic/CSV/source and offline UI checks."""
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(name):
    return json.loads((HERE / name).read_text())


def csv_rows(name):
    with (HERE / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


analysis, feedback = read('analysis.json'), read('feedback.json')
pairs, events = csv_rows('pairs.csv'), csv_rows('changed_events.csv')
assert len(pairs) == 80 and len(events) == 192
assert len({(p['seed'], p['color'], p['opponent']) for p in pairs}) == 80
assert Counter('up' if float(p['score_delta']) > 0 else 'down' if float(p['score_delta']) < 0 else 'same' for p in pairs) == dict(up=39, down=23, same=18)
assert sum(int(p['changed_actions']) for p in pairs) == 192
assert sum(int(p['missile_delta']) for p in pairs) == 25
assert all(int(e['received_same_chosen']) == int(e['team_same_target_physical']) == 0 for e in events)
assert sum(int(e['teammate_pending_same_chosen']) > 0 for e in events) == 6
assert sum(int(e['same_frame_other_accepted_same_chosen']) > 0 for e in events) == 16
commands, launches, shadow = csv_rows('fire_commands.csv'), csv_rows('launches.csv'), csv_rows('shadow_exclusions.csv')
assert Counter(c['variant'] for c in commands) == dict(A=947, TF2=966)
assert Counter(s['variant'] for s in shadow) == dict(A=160, TF2=121)
assert sum(not m['target'] for m in launches) == 1
for p in pairs:
    for variant, prefix in (('A', 'a'), ('TF2', 'tf2')):
        assert sum(m['pair_id'] == p['pair_id'] and m['variant'] == variant for m in launches) == int(p[prefix + '_missiles'])
        assert sum(c['pair_id'] == p['pair_id'] and c['variant'] == variant for c in commands) == int(p[prefix + '_fire_commands'])
assert len(csv_rows('feedback_pairs.csv')) == 80
assert feedback['counts'] == dict(changed_pairs=72, changed_actor_observed_next_frame=71,
    next_frame_shot_feedback_diff=71, team_steering_diverged=70,
    team_steering_diverged_at_next_frame=6, first_actor_steering_diverged=53)
formal = json.loads((ROOT / 'experiments/2026-10-04_tf2-recovery/final_aggregate.json').read_text())
stats = {}
for opponent in ('H4', 'BenchMark'):
    by_seed = {}
    for p in pairs:
        if p['opponent'] == opponent:
            by_seed.setdefault(p['seed'], []).append(float(p['score_delta']))
    assert len(by_seed) == 20 and all(len(v) == 2 for v in by_seed.values())
    ds = [sum(v) / 2 for v in by_seed.values()]
    mean = sum(ds) / len(ds)
    se = math.sqrt(sum((d - mean) ** 2 for d in ds) / (len(ds) - 1) / len(ds))
    expected = formal['comparisons'][opponent]['delta']
    assert math.isclose(mean, expected['mean'], abs_tol=1e-14)
    assert math.isclose(se, expected['se'], abs_tol=1e-14)
    stats[opponent] = dict(mean=mean, se=se, ratio=mean/se)
source_counts = {}
for filename, implementation in (('source_verification.json', 'analyze.py'), ('feedback_source_verification.json', 'feedback.py')):
    manifest = read(filename)
    for relative, entry in manifest['files'].items():
        path = ROOT / relative
        assert path.stat().st_size == entry['bytes'] and digest(path) == entry['sha256'], relative
    assert digest(HERE / implementation) == manifest['implementation_sha256']
    source_counts[filename] = len(manifest['files'])
html = (HERE / 'review.html').read_text()
embedded = re.search(r'<script id="review-data" type="application/json">(.*?)</script>', html, re.S).group(1)
assert json.loads(embedded) == dict(pairs=analysis['pairs'], events=analysis['events'])
script = re.findall(r'<script>(.*?)</script>', html, re.S)[0]
# DOM stub checks actual filtering/detail logic; it does not test browser rendering.
harness = r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync(process.argv[2],'utf8'), payload=fs.readFileSync(process.argv[3],'utf8');
const elements={};for(const id of ['review-data','opponent','outcome','coverage','reset','count','pairs','plot','detail'])
 elements[id]={textContent:id==='review-data'?payload:'',innerHTML:'',value:'all',addEventListener(){}};
const context={document:{getElementById:id=>elements[id],querySelectorAll:()=>[]}};vm.createContext(context);vm.runInContext(source,context);
assert(elements.count.textContent.startsWith('80組'));
elements.opponent.value='H4';elements.outcome.value='negative';context.render();assert(elements.count.textContent.startsWith('13組'));
elements.reset.onclick();elements.coverage.value='yes';context.render();assert(elements.count.textContent.startsWith('4組'));
elements.outcome.value='negative';context.render();assert(elements.count.textContent.startsWith('0組'));
elements.reset.onclick();context.choose(8);assert(elements.detail.innerHTML.includes('26100412'));
assert(elements.detail.innerHTML.includes('Red/RedF4'));context.choose(17);assert(elements.detail.innerHTML.includes('標的変更なし'));
console.log('JS syntax/filter/reset/pair selection: passed');
'''
with tempfile.TemporaryDirectory() as directory:
    temp = Path(directory)
    (temp / 'review.js').write_text(script)
    (temp / 'data.json').write_text(embedded)
    (temp / 'check.cjs').write_text(harness)
    subprocess.run(['node', '--check', str(temp / 'review.js')], check=True, capture_output=True, text=True)
    ui = subprocess.run(['node', str(temp / 'check.cjs'), str(temp / 'review.js'), str(temp / 'data.json')], check=True, capture_output=True, text=True)
result = dict(status='passed', pair_count=80, changed_events=192, command_count=len(commands), launch_count=len(launches),
    consumed_source_counts=source_counts, independent_seed_arithmetic=stats, local_ray_torch_simulator_started=False,
    ui=dict(javascript_syntax='passed', embedded_data='passed', filter_reset_selection='passed', actual_browser_rendering='not_checked'),
    verified_artifacts_sha256={name: digest(HERE / name) for name in ('analyze.py', 'feedback.py', 'build_review.py', 'analysis.json',
        'feedback.json', 'pairs.csv', 'changed_events.csv', 'fire_commands.csv', 'launches.csv', 'shadow_exclusions.csv',
        'feedback_pairs.csv', 'review.html', 'source_verification.json', 'feedback_source_verification.json')})
(HERE / 'verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
print(json.dumps(result, ensure_ascii=False, indent=2))
