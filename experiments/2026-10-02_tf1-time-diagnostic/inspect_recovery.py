"""Post-recovery diagnosis; frozen v1 remains failed and is never rewritten."""
import gzip
import hashlib
import itertools
import json
import math
from pathlib import Path
import sys
import zlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RUN_ID='cpu_tf1_time_diag_20261002T143722Z_97e159'
OLD_ID='cpu_tf1_fresh_p1_20261002T083039Z_43c254'
TIMING_FIELDS={'adapter_seconds','measurement_seconds'}


def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def encode(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n'


def project(row,file):
    if file=='fallback.jsonl.gz':return {k:v for k,v in row.items() if k not in TIMING_FIELDS}
    return row


def partial_rows(path):
    decoder=zlib.decompressobj(16+zlib.MAX_WBITS);pending=b''
    with path.open('rb') as stream:
        while chunk:=stream.read(65536):
            pending+=decoder.decompress(chunk)
            lines=pending.split(b'\n');pending=lines.pop()
            for line in lines:yield json.loads(line)
    assert not decoder.eof,'old failed stream must retain its missing footer'


def prefix_compare(old,new,file,anchor):
    old_digest=hashlib.sha256();projected_digest=hashlib.sha256();count=0
    differences={k:0 for k in TIMING_FIELDS}
    with gzip.open(new,'rt') as stream:
        for a in partial_rows(old):
            line=next(stream,None);assert line is not None,'completed run prefix too short'
            b=json.loads(line)
            # First verify the exact old, flawed projection frozen into v1.
            frozen={k:v for k,v in a.items() if k!='adapter_seconds'} if file=='fallback.jsonl.gz' else a
            old_digest.update(encode(frozen))
            assert project(a,file)==project(b,file),('non-timing mismatch',file,count)
            projected_digest.update(encode(project(b,file)))
            if file=='fallback.jsonl.gz':
                for k in TIMING_FIELDS:
                    assert math.isfinite(a[k]) and math.isfinite(b[k]) and min(a[k],b[k])>=0
                    differences[k]+=a[k]!=b[k]
            count+=1
    assert count==anchor['records'] and old_digest.hexdigest()==anchor['sha256']
    return dict(records=count,matched_excluding_timing=True,projected_sha256=projected_digest.hexdigest(),
        excluded_timing_differences=differences if file=='fallback.jsonl.gz' else {})


def selftest():
    a=dict(adapter_seconds=.01,measurement_seconds=.002,time=3,raw_nn_action=[{'target':1}],decision={'chosen_target':None})
    b=dict(a,adapter_seconds=.02,measurement_seconds=.003)
    assert project(a,'fallback.jsonl.gz')==project(b,'fallback.jsonl.gz')
    for k,v in [('time',4),('raw_nn_action',[{'target':2}]),('decision',{'chosen_target':2}),('rng_before_sha256','tampered')]:
        c=dict(b);c[k]=v
        assert project(a,'fallback.jsonl.gz')!=project(c,'fallback.jsonl.gz')
    assert project(a,'trace.jsonl.gz')!=project(b,'trace.jsonl.gz')


def main():
    selftest()
    run=HERE/'recovered/files'/RUN_ID;spec=read(HERE/'manifest.json');state=read(run/'summary.json')
    index=read(HERE/'recovery_checks/output-index.json')
    selected=[r.get('fileName') or r.get('fileNameNullable') for r in index]
    selected=[n for n in selected if n.startswith('cpu_tf1_time_diag_') and '/__pycache__/' not in n]
    assert len(selected)==len(set(selected))==96 and {n.split('/')[0] for n in selected}=={RUN_ID}
    for name in selected:assert (HERE/'recovered/files'/name).is_file(),name
    meta=read(HERE/'recovered/kernel-metadata.json');assert meta['id']==136793470 and meta['currentVersionNumber']==1
    assert meta['isPrivate'] and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['kernelDataSources']==['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11']
    def codes(nb):return [''.join(c['source']) if isinstance(c['source'],list) else c['source'] for c in nb['cells'] if c['cell_type']=='code']
    assert codes(read(HERE/'recovered/defence-ai16.ipynb'))==codes(read(ROOT/'kaggle_nb/notebooks/cpu_tf1_time_diagnostic.ipynb'))
    assert read(HERE/'recovery_checks/status.json')['status']=='error'
    assert state['comparison']==read(run/'comparison_spec.json')==spec
    assert state['plan_id']==spec['plan_id'] and state['run_id']==RUN_ID and state['planned_matches']==2
    assert state['status']=='failed' and state['failure_stage']=='checking_diagnostic'
    assert state['reason']=="('failed prefix mismatch', 'fallback.jsonl.gz')"
    assert state['matches']==[] and state['error_matches']==1 and state['active_match']=='00_profiled_full'
    assert state['performance_samples_added']==0 and state['auto_adopt'] is False and state['replay_check'] is None
    assert not (run/'matches/01_baseline_full').exists()
    for name,h in spec['helper_sha256'].items():assert sha(run/'helpers'/name)==h,name
    for name,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/name)==h,name
    assert sha(run/spec['base_spec']['zip_name'])==spec['base_spec']['zip_sha256']
    assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
    for v in spec['weight_manifest']['candidates'].values():
        weight=run/'weights_input'/v['file'];assert sha(weight)==v['sha256'] and weight.stat().st_size==v['bytes']
    frozen=ROOT/'experiments/2026-10-02_target-fallback-implementation/recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798'
    assert read(run/'environment.json')==state['environment']==read(frozen/'environment.json')
    dest=run/'matches/00_profiled_full';card=spec['schedule'][0]
    expected=dict(spec['base_spec']['agent_files'],**{'model.pth':spec['fixed_weight_sha256'],
        '__init__.py':spec['agent_sha256']['eager_dependency'],
        'checkpoint.json':hashlib.sha256(spec['checkpoint_text']['L50'].encode()).hexdigest()})
    assert read(dest/'agent_manifest.json')==expected
    assert (dest/'active_checkpoint.json').read_text()==spec['checkpoint_text']['L50']
    for name,h in expected.items():assert sha(run/'payload/eval/SubmissionAgent'/name)==h,name
    sys.path.insert(0,str(run/'helpers'))
    from fallback_verify import check_match
    from check_result import check_result
    from time_diag_verify import prefix_check
    checked=dict(check_result(dest,card['color']),**check_match(dest,card,None))
    # Replay the original error rather than silently changing the saved checker.
    try:prefix_check(dest,spec['failed_prefix'])
    except AssertionError as exc:assert exc.args==(('failed prefix mismatch','fallback.jsonl.gz'),)
    else:raise AssertionError('original v1 mismatch was not reproduced')
    old=ROOT/'experiments/2026-10-02_tf1-fresh/part1_recovered/files'/OLD_ID/'matches/12_26100211_Red_BenchMark_A'
    old_inventory=read(ROOT/'experiments/2026-10-02_tf1-fresh/part1_recovery_inventory.json')
    assert sha(old/'rng_initial.json')==sha(dest/'rng_initial.json')==spec['failed_prefix']['rng_initial_sha256']
    prefix={}
    for file,anchor in spec['failed_prefix']['streams'].items():
        name=f'{OLD_ID}/matches/12_26100211_Red_BenchMark_A/{file}'
        assert sha(old/file)==old_inventory[name]['sha256']
        prefix[file]=prefix_compare(old/file,dest/file,file,anchor)
    profile=read(dest/'profile.json');assert profile['completed'] and profile['final'] and profile['active_sections']==[]
    assert profile['environment_steps']==checked['trace']['steps']==1800 and profile['simulation_seconds']==1800
    assert 0<profile['elapsed_seconds']<1800 and 0<profile['peak_rss_bytes']<7.5*1024**3
    for values in profile['sections'].values():
        assert type(values['calls']) is int and values['calls']>0
        assert all(math.isfinite(v) and v>=0 for k,v in values.items() if k!='calls')
        assert values['exclusive_wall_seconds']<=values['wall_seconds']+1e-8
        assert values['exclusive_cpu_seconds']<=values['cpu_seconds']+1e-8
    assert profile['sections']['env_step']['calls']==1800
    grouped={}
    for name,value in profile['sections'].items():
        group='trace' if name.startswith('trace_') else 'adapter' if name.startswith('adapter_') else 'policy' if name.startswith('policy_') else name
        grouped[group]=grouped.get(group,0.)+value['exclusive_wall_seconds']
    grouped['other_unattributed']=profile['elapsed_seconds']-sum(grouped.values())
    assert grouped['other_unattributed']>=0
    assert not any(n in sys.modules for n in ('torch','ray','ASRCAISim1'))
    inventory={name:dict(bytes=(HERE/'recovered/files'/name).stat().st_size,sha256=sha(HERE/'recovered/files'/name)) for name in selected}
    for name in ('defence-ai16.ipynb','kernel-metadata.json','kernel-log.json','kernel-log.txt'):
        path=HERE/'recovered'/name;inventory['api/'+name]=dict(bytes=path.stat().st_size,sha256=sha(path))
    report=dict(status='failed_time_diagnostic_recovered',run_id=RUN_ID,plan_id=spec['plan_id'],
        recovered_output_files=96,recovered_api_artifacts=4,total_recovered_bytes=sum(v['bytes'] for v in inventory.values()),
        notebook_status='failed',notebook_error_matches=1,completed_matches_verified=1,
        match_errors=0,checker_failures=1,baseline_matches_started=0,full_two_run_replay_verified=False,
        elapsed_seconds=state['elapsed_seconds'],performance_samples_added=0,auto_adopt=False,
        frozen_v1_failure_preserved=True,original_checker_failure_reproduced=True,
        root_cause='measurement_seconds omitted from v1 timing-only exclusion',
        corrected_posthoc_prefix=prefix,match_check=checked,profile=profile,exclusive_wall_groups=grouped,
        performance_status='not_evaluable',performance_completed_cards=12,performance_remaining_cards=148,
        resumption_allowed=False,next_step='correct timing-only prefix checker and run missing baseline diagnostic',
        local_tests=['only two top-level wall-time fields excluded from fallback prefix',
            'time/NN action/decision/RNG tampering rejected; all other streams compared without projection',
            'old frozen prefix hashes and original v1 failure reproduced on real recovered data',
            'all recovered provenance and match integrity checked; no local simulator/torch/Ray imports'])
    for name,value in [('recovery_inventory.json',inventory),('recovery_verification.json',report)]:
        (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('status','completed_matches_verified','match_errors','checker_failures','elapsed_seconds','exclusive_wall_groups','resumption_allowed')},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
