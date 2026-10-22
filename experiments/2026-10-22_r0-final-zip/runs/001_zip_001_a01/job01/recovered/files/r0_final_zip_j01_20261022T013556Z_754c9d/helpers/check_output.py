"""実ZIP・原スコア・cold/CPU/応答と全出力を純stdlibで独立検算。"""
import ast
import hashlib
from pathlib import Path
import sys
import zipfile
from pool_data import read,save,sha,verify_binding

def verify_match(dest,card,spec,job):
    from check_result import check_result
    dest=Path(dest);m=read(dest/'metrics.json');checked=check_result(dest,card)
    assert m['card']==read(dest/'card.json')==card and m['completed'] and m['failure'] is None
    assert m['python_executable']=='/tmp/defence_submission_venv310/bin/python' and m['torch_threads']==1 and len(m['cpu_affinity'])==4
    assert m['rng_seed_sources']==['random','numpy','torch','simulator']
    for color in ('Red','Blue'):
        times=m['first_factory_inclusive_seconds'][color]
        assert len(times)==len(m['team_action_seconds'][color]) and times and all(0<=t<3.0 for t in times)
    expected_packages={'FinalAgent',card['opponent'].replace('/','.')}
    records=m['policy_records'];assert set(records)==expected_packages
    required={'getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy'}
    focal=spec['packages'][job['arm']]['files_sha256'];binding=spec['cpu_binding']
    origins={'FinalAgent':('CpuPolicy',focal['__init__.py']),
             'MirrorAgent':('CpuPolicy',focal['__init__.py']),
             'FinalL50':('CpuPolicy',binding['c0_members']['__init__.py']),
             'H4':('H4Policy',spec['archives']['H4']['members']['__init__.py']),
             'Agents.BenchMark':('DummyPolicy',spec['bundle_files']['payload/eval/Agents/BenchMark/__init__.py'])}
    l50=expected_packages&{'FinalAgent','FinalL50','MirrorAgent'}
    for name,record in records.items():
        assert set(record['called_functions'])==required and all(n>0 for n in record['called_functions'].values())
        assert record['factories']==len(record['policies'])==1
        for policy in record['policies']:
            assert policy['policy_class']==name+'.'+origins[name][0] and policy['module_sha256']==origins[name][1]
            assert policy['reset_calls']==1 and policy['step_calls']>0
            if name in l50:assert policy['model_none_at_factory'] and policy['cold_loads']==1
        if name in l50:
            assert record['state_dict_tensors']==315 and record['state_dict_finite_cpu']
            assert record['forward_calls']>0 and record['last_forward']==dict(valid=True,hidden_elements=512,active_logits=37)
    assert set(m['static_mask_scope'])==l50
    for name,scope in m['static_mask_scope'].items():
        assert scope['restored'] and scope['source_sha256']==spec['torch_internal_ast_sha256']
        assert scope['entries']==scope['exits']>0 and scope['static_calls']>0 and scope['fallback_calls']==0
    for color,values in m['actual_policies'].items():
        expected='FinalAgent' if color==card['color'] else card['opponent'].replace('/','.')
        assert values
        for full_name,item in values.items():
            assert full_name.split('_')[0]==color and item['package']==expected
            assert item['policy_class']==expected+'.'+origins[expected][0] and item['module_sha256']==origins[expected][1]
    checked.update(factory_inclusive_max={c:max(m['first_factory_inclusive_seconds'][c]) for c in ('Red','Blue')},
        cold_loads={p:sum(x['cold_loads'] for x in r['policies']) for p,r in records.items() if p in l50},
        forward_calls={p:records[p]['forward_calls'] for p in l50},metrics_sha256=sha(dest/'metrics.json'),
        result_sha256=sha(dest/'0/validation_results.json'))
    return checked

def verify(root,spec,job):
    root=Path(root)
    assert read(root/'campaign.json')==spec and read(root/'job.json')==job and read(root/'cpu_binding.json')==spec['cpu_binding']
    assert read(root/'summary.json')['status']=='complete_pending_api_recovery'
    assert read(root/'environment.json')==spec['bundle_environment'] and sha(root/'input_bundle_manifest.json')==spec['bundle_manifest_sha256']
    assert read(root/'distribution_manifest.json')==spec['distribution']
    for name,pin in spec['helpers_sha256'].items():assert sha(root/'helpers'/name)==pin,name
    package=spec['packages'][job['arm']];path=root/'submission'/package['name']
    assert sha(path)==package['zip_sha256'] and path.stat().st_size==package['zip_bytes']<=64000000
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==13
        assert {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==package['files_sha256']
        for n in z.namelist():
            assert n==Path(n).name
            if n.endswith('.py'):ast.parse(z.read(n))
    installed=read(root/'zip_installed.json')
    final=read(root/'zip_after_matches.json')
    assert installed['status']=='passed' and installed['installed_from_actual_zip'] and installed['zip_sha256']==package['zip_sha256']
    expected={n:package['files_sha256'] if n!='FinalL50' else spec['cpu_binding']['c0_members'] for n in ('FinalAgent','MirrorAgent','FinalL50')}
    assert installed['packages']==final['packages']==expected
    assert final['zip_sha256']==package['zip_sha256']
    matches=[verify_match(root/'matches'/c['card_id'],c,spec,job) for c in job['schedule']]
    assert {p.name for p in (root/'matches').iterdir() if p.is_dir()}=={c['card_id'] for c in job['schedule']}
    inventory=read(root/'evidence_inventory.json')
    actual={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p.name not in ('evidence_inventory.json','pool_receipt.json','complete.log')}
    assert actual==set(inventory),'output inventory missing/extra'
    for n,item in inventory.items():
        p=root/n;assert p.resolve().is_relative_to(root.resolve()) and p.stat().st_size==item['bytes'] and sha(p)==item['sha256'],n
    return dict(status='passed',job=job['job'],arm=job['arm'],verified_matches=len(matches),matches=matches,
        diagnostic_verified_full_matches=len(matches),performance_samples_added=0,zip_sha256=package['zip_sha256'],
        submission_zip_offline_verified_for_assigned_cards=True,submitted=False,performance_evaluated_here=False,prior_performance_confirmed=spec['performance_verified'])

def prerequisites(root,input_root):
    from artifacts import find_inputs
    root=Path(root);spec=read(root/'campaign.json');job=read(root/'job.json');verify_binding(spec['cpu_binding'])
    gates=read(root/'recovery_gates.json');assert set(gates)=={str(n) for n in job['requires']}
    for key,gate in gates.items():
        assert gate['status']=='api_and_all_files_verified'
        matches=[p for p in find_inputs(input_root,'pool_receipt.json') if sha(p)==gate['receipt_sha256']]
        assert len(matches)==1 and read(matches[0])['status']=='native_complete_pending_api_recovery'
        assert read(matches[0].parent/'campaign.json')==spec
    save(root/'prerequisites_checked.json',dict(status='passed',gates=sorted(gates),warmup=False))

def complete(root):
    root=Path(root)
    inventory={str(p.relative_to(root)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in root.rglob('*')
        if p.is_file() and p.name not in ('evidence_inventory.json','pool_receipt.json','complete.log')}
    save(root/'evidence_inventory.json',inventory);spec=read(root/'campaign.json');job=read(root/'job.json')
    report=verify(root,spec,job)
    save(root/'pool_receipt.json',dict(status='native_complete_pending_api_recovery',job=job['job'],
        verified_matches=report['verified_matches'],diagnostic_verified_full_matches=report['verified_matches'],
        inventory_sha256=sha(root/'evidence_inventory.json'),zip_sha256=report['zip_sha256'],performance_samples_added=0))

if __name__=='__main__':
    if sys.argv[1]=='prerequisites':prerequisites(*sys.argv[2:])
    elif sys.argv[1]=='complete':complete(sys.argv[2])
