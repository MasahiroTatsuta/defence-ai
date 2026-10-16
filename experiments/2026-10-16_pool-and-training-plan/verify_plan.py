"""設計の整合性と採否の境界を検査。対戦/native/modelロードは行わない。"""
from collections import Counter, defaultdict
from decimal import Decimal
import csv
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import re
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def read(name):
    return json.loads((HERE/name).read_bytes())


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):
            h.update(b)
    return h.hexdigest()


def mapping_only_yaml(text):
    """既存train_argsの辞書/スカラー部分だけ。未対応構文は拒否し、依存を増やさない。"""
    root={};stack=[(-1,root)]
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        assert '\t' not in line and not line.lstrip().startswith('-')
        indent=len(line)-len(line.lstrip())
        key,value=line.strip().split(':',1);value=value.strip()
        while stack[-1][0]>=indent:
            stack.pop()
        parent=stack[-1][1]
        assert key not in parent
        if not value:
            parent[key]={};stack.append((indent,parent[key]))
        else:
            try:
                item=json.loads(value)
            except json.JSONDecodeError:
                try:
                    item=float(value)
                except ValueError:
                    assert re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',value),value
                    item=value
            parent[key]=item
    return root


def main():
    checks=[];manifest=read('source_manifest.json')
    for path,pin in manifest['sources_sha256'].items():
        assert sha(ROOT/path)==pin,path
    for path,pin in manifest['nr1_candidate_sources_sha256'].items():
        assert sha(ROOT/'experiments/2026-10-16_nr1-behavior'/path)==pin
    for item in manifest['archives'].values():
        assert sha(ROOT/item['path'])==item['sha256']
        with zipfile.ZipFile(ROOT/item['path']) as z:
            assert {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==item['members']
    assert sha(ROOT/manifest['v110_input']['path'])==manifest['v110_input']['sha256']
    checks.append('source, 2 ZIP/all members, NR1 code and v1.1.0 input SHA')

    ledger=read('seed_ledger.json');prior=set(ledger['known_prior_seeds'])
    groups=[set(xs) for track in ledger['cpu_reservations'].values() for xs in track.values()]
    fresh=set.union(*groups)
    assert len(fresh)==sum(map(len,groups))==ledger['new_cpu_seed_count']==145
    assert len(prior)==ledger['known_prior_count']==433 and not fresh&prior
    assert set(range(26100630,26100650))<=prior
    for path,receipt in ledger['prior_sources'].items():
        assert sha(ROOT/path)==receipt['sha256']
    for name in ('gpu_smoke_episode_seed_range','gpu_training_episode_seed_range'):
        r=ledger[name]
        assert 0<=r['first']<=r['last']<2**32
        assert not any(r['first']<=x<=r['last'] for x in fresh|prior)
    assert ledger['gpu_smoke_episode_seed_range']['last']<ledger['gpu_training_episode_seed_range']['first']
    assert ledger['training_rng_seed'] not in fresh|prior
    assert ledger['smoke_rng_seed'] not in fresh|prior
    checks.append('433 known fixed seeds plus explicit historical reservation; 145 disjoint CPU seeds; GPU ranges and RNG seeds')

    spec=read('comparison_spec.json');rows=list(csv.DictReader((HERE/'cards.csv').open(newline='')))
    assert len(rows)==len({r['card_id'] for r in rows})==spec['max_cpu_matches']==1598
    blocks=defaultdict(list)
    for row in rows:
        blocks[row['block_id']].append(row)
    for key,rs in blocks.items():
        assert len(rs)==len({r['variant'] for r in rs})==int(rs[0]['block_size']),key
        assert list(map(int,(r['position'] for r in rs)))==list(range(1,len(rs)+1))
        assert len({(r['track'],r['stage'],r['seed'],r['opponent'],r['color'],r['role']) for r in rs})==1
    for track,variants in spec['variants'].items():
        counts=Counter(r['stage'] for r in rows if r['track']==track)
        assert dict(counts)==spec['count_by_track_stage'][track]
        for stage,n in (('exploration',20),('confirmation',50)):
            stage_rows=[r for r in rows if r['track']==track and r['stage']==stage]
            seeds=ledger['cpu_reservations'][track][stage]
            expected={(s,o,c,v) for s in seeds for o in ('H4','FrozenL50') for c in ('Red','Blue') for v in variants}
            got={(int(r['seed']),r['opponent'],r['color'],r['variant']) for r in stage_rows if r['role']=='primary'}
            assert got==expected and len(got)==n*2*2*len(variants)
            bm=[r for r in stage_rows if r['role']=='benchmark_guard']
            expected_bm={(s,'BenchMark',c,v) for s in seeds[:5 if stage=='exploration' else 10] for c in ('Red','Blue') for v in variants}
            assert {(int(r['seed']),r['opponent'],r['color'],r['variant']) for r in bm}==expected_bm
            for opponent,color in itertools.product(('H4','FrozenL50'),('Red','Blue')):
                first=Counter(r['variant'] for r in stage_rows if r['opponent']==opponent and r['color']==color and r['position']=='1')
                assert max(first.values())-min(first.values())<=1
    binding=json.loads((ROOT/'experiments/2026-10-16_nr1-behavior/binding.json').read_bytes())
    inherited=[r for r in rows if r['stage']=='inherited_behavior']
    assert [(int(r['seed']),r['opponent'],r['color'],r['variant']) for r in inherited]==[
        (r['seed'],r['opponent'],r['color'],'C0' if r['variant']=='L50' else 'NR1') for r in binding['cards']]
    assert sum(r['role']=='diagnostic' for r in rows)==48
    checks.append('all 1,598 conditional cards; complete matrices/blocks/order balance; original 8 NR1 diagnostics unchanged')

    training=read('training_spec.json')
    baseline=mapping_only_yaml(training['baseline_train_args_yaml'])['Learner']
    baseline.update(seed=26101900,time_limit=10800)
    assert baseline==training['train_args'],(set(baseline)^set(training['train_args']))
    assert training['train_args']['batch_size']==4
    assert training['train_args']['replay_buffer_config']['maximum_episodes']==64
    assert training['train_args']['replay_buffer_config']['capacity']==20000
    with zipfile.ZipFile(ROOT/manifest['archives']['C0']['path']) as z:
        assert training['agent_config']==json.loads(z.read('agent_config.json'))
        assert training['model_config']==json.loads(z.read('model_config.json'))
    assert training['initial_weight_sha256']==manifest['archives']['C0']['members']['model.pth']
    assert training['changed_factors_only']==['opponent-generation regime']
    reward=read('reward_spec.json')
    assert [r['model'] for r in reward['active_order']]==['MyReward01-1','MyRewardSample01','MyReward02']
    reward_source=json.loads((ROOT/'simulator/sample/scripts/R8Contest/HandyRLSample/configs/R8_contest_agent_ruler_reward_models.json').read_bytes())['Factory']['Reward']
    assert all(reward['models'][k]==reward_source[k] for k in reward['models'])
    old_payload=json.loads((ROOT/'experiments/2026-09-17_gpu-smoke/payload_manifest.json').read_bytes())
    old_summary=json.loads((ROOT/'experiments/2026-09-21_gpu-duration/recovered/gpu_duration_20260921T141918Z_a9558c/summary.json').read_bytes())
    for name in ('R8_contest_agent_ruler_reward_models.json','R8_contest_learning_config_S_phase2_dense.json'):
        key=f'sample/configs/{name}'
        assert sha(ROOT/f'simulator/sample/scripts/R8Contest/HandyRLSample/configs/{name}')==old_payload['source_sha256'][key]==old_summary['base_source_sha256'][key]
    checks.append('full train_args equals actual L50 run except declared seed/time; exact ZIP configs; reward JSON/active callbacks match actual L50 source hashes')

    module_spec=importlib.util.spec_from_file_location('prereg_rules',HERE/'analysis_rules.py')
    rules=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(rules)
    assert rules.summary(['.1','.3'])==dict(n=2,mean=Decimal('.2'),se=Decimal('.1'))
    def fixture(differences=('.1','.3'),bm=None):
        result=[]
        for s,d in enumerate(differences,1):
            for o,c in itertools.product(('H4','FrozenL50','BenchMark'),('Red','Blue')):
                for v in ('C0','NR1'):
                    delta=Decimal(str(d if o!='BenchMark' or bm is None else bm))
                    result.append(dict(seed=s,opponent=o,color=c,variant=v,
                                       score=Decimal('.5')+(delta if v=='NR1' else 0)))
        return result
    def calc(rs):
        return rules.aggregate_difference(rs,[1,2],[1,2],'NR1','C0')
    assert calc(fixture())['eligible']  # mean == +2 SE、別算術で既知。
    assert not calc(fixture(('.1','.1')))['eligible']  # SE=0を有意改善に変換しない。
    assert 'benchmark_harm' in calc(fixture(bm='-.01'))['reasons']
    damaged=fixture()
    for r in damaged:
        if r['opponent']=='FrozenL50' and r['variant']=='NR1':
            r['score']=Decimal('.49')
    assert 'negative_primary_opponent_mean' in calc(damaged)['reasons']
    rejected=0
    for corrupt in (fixture()[:-1],fixture()+fixture()[:1],
                    [dict(r,score='NaN') if i==0 else r for i,r in enumerate(fixture())],
                    [dict(r,error=True) if i==0 else r for i,r in enumerate(fixture())]):
        try:
            calc(corrupt)
        except ValueError:
            rejected+=1
    assert rejected==4
    def fake(candidate,reference,passed,mean='.2'):
        return dict(candidate=candidate,reference=reference,eligible=passed,primary=dict(mean=Decimal(mean)))
    ar,br=fake('A','C0',True),fake('B','C0',True)
    assert rules.select_training_candidate(dict(A=ar,B=br))=='A'
    assert rules.select_training_candidate(dict(A=ar,B=fake('B','C0',True,'.21')))=='B'
    assert rules.select_training_candidate(dict(A=fake('A','C0',False),B=fake('B','C0',False))) is None
    reports={'A-C0':fake('A','C0',False),'B-C0':br,'B-A':fake('B','A',False)}
    assert rules.confirm_training_candidate('A',reports)['improved_candidate'] is None
    assert rules.confirm_training_candidate('B',reports)['improved_candidate']=='B'
    assert not rules.confirm_training_candidate('B',reports)['distribution_hypothesis_supported']
    reports['B-A']=fake('B','A',True)
    assert rules.confirm_training_candidate('B',reports)['distribution_hypothesis_supported']
    checks.append('known SE/+2SE boundary; zero SE, harm, missing/duplicate/NaN/errors; fixed selection/tie/no-fallback and attribution')

    limits=read('execution_limits.json')
    assert limits['gpu']['main_training_hours_total']*60+limits['gpu']['smoke_minutes_total']+limits['gpu']['setup_minutes']+limits['gpu']['shutdown_drain_minutes_total']+limits['gpu']['verification_save_minutes']==480
    assert limits['cpu']['max_parallel_after_recovery']==4<limits['cpu']['reported_available_cpu_slots']
    assert limits['native_matches_started']==limits['api_calls']==0 and not limits['training_started']
    for path in HERE.glob('*.md'):
        for target in re.findall(r'\]\(([^)]+)\)',path.read_text()):
            if not target.startswith(('https://','http://','#')):
                destination=(path.parent/target.split('#')[0]).resolve()
                if destination!=HERE/'verification.json':
                    assert destination.exists(),(path,target)
    assert b'\r\n' not in (HERE/'cards.csv').read_bytes()
    checks.append('8h GPU budget; 4/5 CPU slot cap; local links/CSV LF; zero execution/communication')
    result=dict(status='passed',checks=checks,cpu_cards=1598,known_prior_seeds=len(prior),new_cpu_reserved_seeds=len(fresh),
                design_artifacts_sha256={p.name:sha(p) for p in sorted(HERE.iterdir()) if p.is_file() and p.name!='verification.json'},
                native_runs=0,weight_loads=0,api_calls=0,performance_samples_added=0)
    (HERE/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='design_artifacts_sha256'},ensure_ascii=False))


if __name__=='__main__':
    main()
