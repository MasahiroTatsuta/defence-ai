"""defence-ai11保存版1の132カード・出所・再現証拠・統計を再検査して回収する。"""
import ast
from collections import Counter
import copy
import hashlib
import json
import math
from pathlib import Path
import shutil
import statistics
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RUN='cpu_weights_resume50_20260930T030335Z_65c3d7'
OLD=ROOT/'experiments/2026-09-30_cpu-startup-diagnostics/recovered/cpu_weights_resume_20260929T124741Z_beb663'
REPLAY=ROOT/'experiments/2026-09-30_cpu-startup-replay/recovered/cpu_startup_replay_20260930T014731Z_5cb2d8'


def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def codes(p):return [''.join(c['source']) for c in read(p)['cells'] if c['cell_type']=='code']
def estimate(xs):return dict(n=len(xs),mean=statistics.mean(xs),se=statistics.stdev(xs)/math.sqrt(len(xs)))


def statistics_equal(actual,expected,path=''):
    """再計算した統計のみ絶対1e-14を許容。原本SHA/対戦経路/採否は厳密一致のまま。"""
    differences=[]
    if isinstance(actual,dict) and isinstance(expected,dict):
        assert actual.keys()==expected.keys(),path
        for key in actual:differences.extend(statistics_equal(actual[key],expected[key],path+'/'+key))
    elif isinstance(actual,list) and isinstance(expected,list):
        assert len(actual)==len(expected),path
        for i,(a,b) in enumerate(zip(actual,expected)):differences.extend(statistics_equal(a,b,path+'/'+str(i)))
    elif isinstance(actual,float) and isinstance(expected,float):
        assert math.isfinite(actual) and math.isfinite(expected) and math.isclose(actual,expected,rel_tol=0,abs_tol=1e-14),path
        if actual!=expected:differences.append(dict(path=path,local=actual,kaggle=expected,absolute_difference=abs(actual-expected)))
    else:assert actual==expected,path
    return differences


def verify(source):
    raw=source/'files'/RUN;meta=read(source/'kernel-metadata.json')
    assert meta['ref']=='masahirotatsuta/defence-ai11' and meta['currentVersionNumber']==1
    assert meta['enableGpu'] is False and meta['enableInternet'] is False
    notebook=codes(source/'defence-ai11.ipynb')
    assert notebook==codes(ROOT/'kaggle_nb/notebooks/cpu_weight_resume50.ipynb')
    values={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(notebook[0]).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('SPEC','COMP_SPEC')}
    base,spec=values['SPEC'],values['COMP_SPEC']
    assert spec==read(raw/'comparison_spec.json')==read(HERE/'manifest.json')
    for n,h in spec['helper_sha256'].items():assert sha(raw/'helpers'/n)==h,n
    for n,h in base['base_files'].items():assert sha(raw/'payload'/n)==h,n
    assert sha(raw/base['zip_name'])==base['zip_sha256']
    for m in spec['weight_manifest']['candidates'].values():assert sha(raw/'weights_input'/m['file'])==m['sha256']
    for label,path in (('old',OLD),('replay',REPLAY)):
        for n,h in spec['sources'][label]['files'].items():assert sha(path/n)==h,n
        for n in ('summary.json','comparison_spec.json'):assert sha(raw/'source_records'/label/n)==sha(path/n)
    assert sha(raw/'source_records/original33_summary.json')==sha(OLD/'resume_source_summary.json')
    assert sha(raw/'source_records/original33_spec.json')==sha(OLD/'resume_source_spec.json')
    state=read(raw/'summary.json');analysis=read(raw/'analysis.json');resume=read(raw/'resume_check.json')
    assert state['status']=='weights_complete_pending_recovery' and state['active_match'] is None
    assert state['error_matches']==0 and state['inherited_matches']==82 and len(state['matches'])==132
    assert state['excluded_replays']==12 and state['resume_verified'] is True
    assert state['environment']==read(raw/'environment.json')==read(OLD/'environment.json')
    origins=copy.deepcopy(spec['origins']);origins['current']['run_id']=RUN
    assert origins==state['origins']==read(raw/'origins.json')
    assert resume['status']=='passed' and resume['inherited_matches']==82 and resume['excluded_replays']==12
    assert state['previous_failures_preserved']==resume['previous_failures_preserved']==['action_timeout','missile_logging']
    sys.path.insert(0,str(raw/'helpers'))
    from resume_verified import verified_row,provenance
    from check_outputs import check_pair,check_outputs
    from full_replay_check import check_full_replay
    from analyze_resume import analyze
    previous=read(OLD/'summary.json');replayed=read(REPLAY/'summary.json')
    times=[];newtimes=[];first_new=[];rss=[];newrss=[];allteams=[];names=[]
    for i,row in enumerate(state['matches']):
        assert [row[k] for k in ('phase','seed','color','opponent','candidate')]==spec['schedule'][i]
        path=raw/row['directory'];names.append(path.name)
        mode='original' if i<81 else 'eager_dependency'
        verified_row(path,row,spec,base,mode)
        origin_key='original33' if i<33 else 'original48' if i<81 else 'replay_new1' if i==81 else 'current'
        container=OLD.name if i<81 else REPLAY.name if i==81 else RUN
        assert row['provenance']==provenance(path,origin_key,container,origins[origin_key],i<82)
        if i<82:
            prior=previous['matches'][i] if i<81 else dict(replayed['matches'][-1],phase='evaluation')
            assert {k:v for k,v in row.items() if k!='provenance'}==prior
            oldpath=(OLD if i<81 else REPLAY)/row['directory']
            for original in oldpath.rglob('*'):
                if original.is_file():assert sha(original)==sha(path/original.relative_to(oldpath))
        metrics=read(path/'metrics.json');own=metrics['team_action_seconds'][row['color']]
        times.extend(own);rss.append(metrics['peak_rss_bytes'])
        allteams.extend(t for seq in metrics['team_action_seconds'].values() for t in seq)
        if i>=82:newtimes.extend(own);first_new.append(own[0]);newrss.append(metrics['peak_rss_bytes'])
        if (i+1)%10==0 or i==131:print('カード検査:',i+1,'/132',flush=True)
    assert len(set(names))==132 and set(names)=={p.name for p in (raw/'matches').iterdir() if p.is_dir()}
    assert max(allteams)<3.0
    last=raw/state['matches'][-1]['directory'];expected=read(last/'agent_manifest.json')
    for n,h in expected.items():assert sha(raw/'payload/eval/SubmissionAgent'/n)==h,n
    pairs=[]
    for i in range(0,132,3):
        group=state['matches'][i:i+3];paths={r['candidate']:raw/r['directory'] for r in group}
        for other in ('A26','B42'):assert check_pair(paths['L50'],paths[other])
        pairs.append(dict(**{k:group[0][k] for k in ('phase','seed','color','opponent')},matched=True,candidates=spec['candidates']))
    assert pairs==state['paired_checks'] and len(pairs)==44
    proofs=[]
    for row in replayed['matches'][:12]:
        name=Path(row['directory']).name;path=raw/'replay_evidence'/name
        checked=check_outputs(path,row);assert all(row[k]==v for k,v in checked.items())
        for p in (REPLAY/row['directory']).rglob('*'):
            if p.is_file():assert sha(p)==sha(path/p.relative_to(REPLAY/row['directory']))
        proof=check_full_replay(raw/row['directory'],path)
        proofs.append(dict(name=name,**proof))
    assert proofs==resume['replay_checks']
    for label,prior in (('action_timeout',OLD/replayed['matches'][-1]['directory']),('missile_logging',OLD/'previous_failed_match')):
        for p in prior.rglob('*'):
            if p.is_file():assert sha(p)==sha(raw/'previous_failures'/label/p.relative_to(prior))
    rounding=statistics_equal(analyze(state,spec),analysis)
    assert analysis['primary']=='no_candidate_selected' and analysis['selection_candidates']==[]
    # 集計コードとは別に、全120評価カードから平均/SEとseed単位の対応差を再計算。
    evaluation=[r for r in state['matches'] if r['phase']=='evaluation'];assert len(evaluation)==120
    index={(r['candidate'],r['opponent'],r['seed'],r['color']):r for r in evaluation};assert len(index)==120
    groups={}
    for candidate in spec['candidates']:
        groups[candidate]={}
        for opponent in spec['opponents']:
            rows=[index[candidate,opponent,s,c] for s in spec['seeds'] for c in spec['colors']]
            seed_values=[statistics.mean(index[candidate,opponent,s,c]['score'] for c in spec['colors']) for s in spec['seeds']]
            result=dict(score=estimate([r['score'] for r in rows]),seed_balanced_score=estimate(seed_values),outcomes=dict(Counter(r['outcome'] for r in rows)))
            for k,v in result.items():statistics_equal(v,analysis['groups'][candidate][opponent][k])
            groups[candidate][opponent]=result
    comparisons={}
    for candidate,baseline in (('A26','L50'),('B42','L50'),('B42','A26')):
        name=candidate+'_minus_'+baseline;comparisons[name]={}
        for opponent in spec['opponents']:
            deltas=[statistics.mean(index[candidate,opponent,s,c]['score']-index[baseline,opponent,s,c]['score'] for c in spec['colors']) for s in spec['seeds']]
            stats=estimate(deltas);statistics_equal(stats,analysis['comparisons'][name][opponent]['delta'])
            comparisons[name][opponent]=dict(**stats,difference_over_se=stats['mean']/stats['se'])
    resolved=copy.deepcopy(origins);resolved['current'].update(kernel=meta['ref'],version=1)
    return dict(status='comparison_verified',kernel=meta['ref'],version=1,run_id=RUN,elapsed_seconds=state['elapsed_seconds'],
        verified_cards=132,smoke_cards=12,evaluation_cards=120,inherited_cards=82,new_cards=50,paired_groups=44,
        replay_proofs=12,excluded_replays=12,current_errors=0,previous_failures_preserved=state['previous_failures_preserved'],
        origin_counts=analysis['origin_counts'],action_calls=len(times),new_action_calls=len(newtimes),
        max_action_seconds=max(times),new_max_action_seconds=max(newtimes),new_max_first_action_seconds=max(first_new),
        peak_rss_bytes=max(rss),new_peak_rss_bytes=max(newrss),groups=groups,comparisons=comparisons,
        statistical_rounding_differences=rounding,statistics_absolute_tolerance=1e-14,
        auto_adopt=False,decision='Keep fixed L50; no candidate meets the planned improvement rule',
        next_step='If continuing B42, collect more paired fresh-seed evaluation with L50 using one code version; do not promote B42 yet',
        limits='10 evaluation seeds per opponent, both colors. A/B training budgets differ. Initialization code changed after card 81; 12 exact replays verified. Historical errors retained.'),resolved


def main(source):
    report,resolved=verify(source);raw=source/'files'/RUN
    destroot=HERE/'recovered'/RUN;binary=ROOT/'checkpoints/2026-09-30_cpu-weight-resume50'/RUN
    inventory={};files=read(source/'inventory.json');assert len(files)==2300
    for filename,item in files.items():
        p=source/'files'/filename;rel=p.relative_to(raw)
        assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes']
        dest=(binary if p.suffix in ('.zip','.pth','.pyc') else destroot)/rel
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
        inventory[str(rel)]=dict(**item,stored=str(dest.relative_to(ROOT)))
    for name in ('defence-ai11.ipynb','kernel-metadata.json','kernel-log.txt','kernel-log.json'):
        p=destroot/name;shutil.copyfile(source/name,p)
        inventory['@api/'+name]=dict(bytes=p.stat().st_size,sha256=sha(p),stored=str(p.relative_to(ROOT)))
    report.update(output_files=2300,output_bytes=sum(v['bytes'] for v in files.values()),api_artifacts=4)
    for name,data in (('recovery_inventory.json',inventory),('recovery_report.json',report),('resolved_origins.json',resolved)):
        (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('groups','comparisons')},ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
