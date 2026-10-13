"""提出準備・診断・比較計画の固定資料とカードをstdlibで検査する。"""
import ast
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def seed_values(value):
    found=set()
    if isinstance(value,dict):
        for key,item in value.items():
            if 'seed' in key.lower():
                if type(item) is int and 26000000 <= item < 27000000:found.add(item)
                if isinstance(item,list):found.update(v for v in item if type(v) is int and 26000000 <= v < 27000000)
            found.update(seed_values(item))
    elif isinstance(value,list):
        for item in value:found.update(seed_values(item))
    return found


def main():
    source=read(HERE/'source_manifest.json');plan=read(HERE/'validation_plan.json');cases=read(HERE/'diagnostic_cases.json')
    for name,digest in source['sources_sha256'].items():assert sha(ROOT/name)==digest,name
    zip_path=ROOT/plan['h4_final_zip']['path'];desktop=Path('/Users/masahiro/Desktop')/zip_path.name
    assert sha(zip_path)==sha(desktop)==source['h4_zip_sha256']==plan['h4_final_zip']['sha256']
    assert zip_path.stat().st_size==source['h4_zip_bytes']==15433 < 64_000_000
    with zipfile.ZipFile(zip_path) as z:
        assert z.testzip() is None and len(z.namelist())==5 and set(z.namelist())==set(source['h4_source_sha256'])
        for name,digest in source['h4_source_sha256'].items():assert hashlib.sha256(z.read(name)).hexdigest()==digest
    limits=plan['limits']
    assert limits['action_seconds']==3.0 and limits['memory_gib']==7.5 and limits['cpu_vcpus']==4
    assert limits['offline'] and limits['private'] and not limits['warmup'] and limits['max_parallel']==2
    assert not plan['new_kaggle_slugs_assigned'] and plan['new_jobs_started']==plan['external_posts']==0
    assert not plan['submitted'] and not plan['h4_final_zip']['passed']
    zcards=plan['h4_final_zip']['validation_cards']
    assert len(zcards)==4 and {(x['opponent'],x['color']) for x in zcards}=={(o,c) for o in ('BenchMark','L50_static_mask') for c in ('Red','Blue')}
    assert {x['seed'] for x in zcards}=={26101301}
    diagnostics=plan['diagnostics']
    assert len(diagnostics['cold_action_cards'])==len(diagnostics['whole_neutrality_cards'])==8
    assert len(diagnostics['known_timeup_pair_cards'])==4
    for field in ('cold_action_cards','whole_neutrality_cards'):
        pairs=Counter((x['seed'],x['opponent'],x['color']) for x in diagnostics[field])
        assert len(pairs)==4 and set(pairs.values())=={2}
        assert {x['seed'] for x in diagnostics[field]}=={26101302}
    for anchor in cases['timeup_anchors']:
        path=ROOT/anchor['raw_path'];assert sha(path)==anchor['raw_sha256']
        raw=read(path);detail,=raw['details'].values()
        assert raw['draw']==1 and detail['endReason']=='TIMEUP' and detail['config']['seed']==anchor['seed'] and raw['own']==anchor['color']
    used=set();old_sources={}
    old_names=subprocess.check_output(['git','ls-tree','-r','--name-only',source['planning_base_commit'],'--','experiments','kaggle_nb','docs'],cwd=ROOT,text=True).splitlines()
    canonical={'campaign.json','design.json','validation_plan.json','manifest.json','execution.json','build_manifest.json'}
    for name in old_names:
        path=ROOT/name
        if path.name not in canonical or not path.is_file():continue
        value=read(path);seeds=seed_values(value)
        if seeds:used.update(seeds);old_sources[name]=dict(sha256=sha(path),seeds=sorted(seeds))
    # 文書で予約してある旧EP1追試も除外する。未知の未固定乱数試合まで保証しない。
    used.update(range(26100630,26100650))
    new_seeds={26101301,26101302,*plan['exploration']['seeds'],*plan['confirmation']['seeds']}
    assert not (used & new_seeds),sorted(used & new_seeds)
    assert not(set(plan['exploration']['seeds']) & set(plan['confirmation']['seeds']))
    explore=plan['exploration']['cards'];confirm=plan['confirmation']['cards']
    assert len(explore)==160 and len({(x['seed'],x['opponent'],x['color'],x['variant']) for x in explore})==160
    assert set(plan['exploration']['seeds'])==set(range(26101310,26101330))
    paired=Counter((x['seed'],x['opponent'],x['color']) for x in explore)
    assert len(paired)==80 and set(paired.values())=={2}
    assert len(confirm)==300 and len({(x['seed'],x['condition'],x['color']) for x in confirm})==300
    assert set(plan['confirmation']['seeds'])==set(range(26101410,26101460))
    assert set(Counter(x['seed'] for x in confirm).values())=={6}
    assert 'BenchMark' in plan['exploration']['primary'] and 'H4' in plan['exploration']['secondary']
    assert not plan['confirmation']['auto_adopt']
    assert plan['calendar']['posting_open_date'] is None and plan['calendar']['daily_post_limit'] is None
    assert not plan['calendar']['deadline_confirmed']
    assert '2026-12-04'==plan['calendar']['conservative_internal_deadline_date']
    model_name=next(n for n in source['sources_sha256'] if n.endswith('R8ContestTorchNNSampleForHandyRL.py'))
    model=ast.parse((ROOT/model_name).read_text())
    assert not any(isinstance(n,ast.Constant) and n.value=='friend_enemy_relative' for node in model.body if isinstance(node,ast.ClassDef) for n in ast.walk(node))
    for p in HERE.glob('*.py'):ast.parse(p.read_text())
    ledger=dict(status='new_reservations_disjoint_from_fixed_legacy_seeds',base_commit=source['planning_base_commit'],
        legacy_seed_count=len(used),legacy_sources=old_sources,legacy_document_only_reservations=list(range(26100630,26100650)),
        new_reserved_seeds=sorted(new_seeds),unknown_unfixed_random_seed_history_not_guaranteed=True)
    (HERE/'seed_ledger.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n')
    report=dict(status='submission_and_improvement_plan_static_verified',checked_at=datetime.now(timezone.utc).isoformat(),
        h4_zip_rebuilt=True,h4_final_zip_offline_validated=False,h4_zip_sha256=sha(zip_path),desktop_sha_equal=True,
        h4_zip_validation_matches=4,cold_neutrality_diagnostics=8,whole_diagnostic_matches=12,conditional_action_matches_max=8,
        exploration_matches=160,exploration_independent_seed_units=20,confirmation_matches=300,confirmation_independent_seed_units=50,
        source_hashes_verified=len(source['sources_sha256']),legacy_seed_count=len(used),new_reserved_seed_count=len(new_seeds),
        legacy_seed_overlap=0,exploration_confirmation_overlap=0,known_outcome_cases_performance_samples_added=0,
        source_code_mechanism_verified='model does not directly consume friend_enemy_relative',
        static_only=True,new_external_posts=0,new_matches_started=0,local_native_or_model_load=False,auto_adopt=False,
        source_sha256={p.name:sha(p) for p in HERE.glob('*') if p.is_file() and p.name!='verification.json'})
    (HERE/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print({k:report[k] for k in ['status','source_hashes_verified','legacy_seed_count','new_reserved_seed_count','exploration_matches','confirmation_matches']})


if __name__=='__main__':
    main()
