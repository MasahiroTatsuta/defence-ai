"""全14受理実装から固定R探索へ。方策・重み・報酬は変更しない。"""
import ast
from pathlib import Path
import shutil

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
OLD=ROOT/'experiments/2026-10-24_rcap-rest-cpu'


def rep(text,old,new):
    assert text.count(old)==1,(old[:80],text.count(old))
    return text.replace(old,new)


def main():
    assert not (HERE/'state.json').exists()
    for name in ['common.py','transport.py','platform_api.py','follow.py','recover.py','watch.py','launch.py','audit.py']:
        shutil.copy2(OLD/name,HERE/name)
    shutil.copytree(OLD/'implementation',HERE/'implementation',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for name in ['package.json','terminal_cache.json']:shutil.copy2(OLD/name,HERE/name)
    shutil.copy2(ROOT/'experiments/2026-10-23_range-position-design/evaluate.py',HERE/'implementation/evaluate.py')
    imp=HERE/'implementation'
    text=(imp/'contract.py').read_text()
    start=text.index('def validate_card(');end=text.index('\n\ndef verify_worker_inputs',start)
    text=text[:start]+'''def validate_card(card,plan):
    if card not in plan['cards'] or card['variant'] not in ('F','Rcap') or card['opponent'] not in ('H4','C0','A25','B26','BenchMark') or card['route']!='R' or card['phase']!=plan['phase'] or card['measurement']!='baseline':raise ValueError('unbound fixed performance card')


def expected_projection(card,plan,binding):
    value={'PoolFocal':plan['variants'][card['variant']]}
    if card['opponent'] in ('C0','A25','B26'):value['PoolOpponent']=binding['packages'][card['opponent']]['members']
    return value
'''+text[end:]
    text=rep(text,"if spec['projection']!={'PoolFocal':plan['variants'][card['variant']],'PoolOpponent':binding['packages']['B26']['members']}","if spec['projection']!=expected_projection(card,plan,binding)")
    (imp/'contract.py').write_text(text);(imp/'build/runtime/contract.py').write_text(text)
    text=(imp/'range_package.py').read_text()
    text=rep(text,"    opponent=package(base/'FinalL50',work/'PoolOpponent','B26',binding)","    opponent=package(base/'FinalL50',work/'PoolOpponent',card['opponent'],binding) if card['opponent'] in ('C0','A25','B26') else None")
    text=rep(text,"    return dict(PoolFocal=plan['variants'][card['variant']],PoolOpponent=opponent)","    result=dict(PoolFocal=plan['variants'][card['variant']])\n    if opponent is not None:result['PoolOpponent']=opponent\n    return result")
    (imp/'range_package.py').write_text(text);(imp/'build/runtime/range_package.py').write_text(text)
    text=(imp/'build/runtime/pool_worker.py').read_text()
    text=rep(text,"        from factory_probe import install as observe_config\n        observe_config(module,package,dest,spec['projection'][package],Path(package))","        if package in spec['projection']:\n            from factory_probe import install as observe_config\n            observe_config(module,package,dest,spec['projection'][package],Path(package))")
    (imp/'build/runtime/pool_worker.py').write_text(text)
    text=(imp/'checks.py').read_text()
    text=rep(text,'verify_build,validate_card','verify_build,validate_card,expected_projection')
    text=rep(text,"expected=dict(PoolFocal=plan['variants'][card['variant']],PoolOpponent=binding['packages']['B26']['members'])","expected=expected_projection(card,plan,binding)")
    text=rep(text,"    for label,variant in [('PoolFocal',card['variant']),('PoolOpponent','F')]:","    probes=[('PoolFocal',card['variant'])]+([('PoolOpponent','F')] if 'PoolOpponent' in expected else [])\n    for label,variant in probes:")
    text=rep(text,"    for color in ('Red','Blue'):\n        if sum(r['cold_model'] for r in calls if r['agent'].startswith(color))!=1", "    nn_colors=('Red','Blue') if card['opponent'] in ('C0','A25','B26') else (card['color'],)\n    for color in nn_colors:\n        if sum(r['cold_model'] for r in calls if r['agent'].startswith(color))!=1")
    start=text.index("if __name__=='__main__':")
    text=text[:start]+'''def check_job(run_root,job,root=HERE):
    run_root=Path(run_root);plan=verify_build(root)
    expected=[c for c in plan['cards'] if c['job_id']==job['id']]
    if job['cards']!=expected or {p.name for p in run_root.iterdir() if p.is_dir()}!={c['card_id'] for c in expected}:raise ValueError('job card coverage differs')
    pairs={}
    for card in expected:pairs.setdefault(card['pair_id'],[]).append(card)
    checked=[]
    for cards in pairs.values():
        if len(cards)!=2:raise ValueError('complete F/Rcap pair required')
        a,b=sorted(cards,key=lambda c:c['variant']!='F')
        checked.append(comparison(run_root/a['card_id'],run_root/b['card_id'],root))
    return dict(status='passed',job_id=job['id'],verified_matches=len(expected),verified_pairs=len(checked),pairs=checked,performance_samples_added=0)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run-root',type=Path,required=True);p.add_argument('--job',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.out.exists():raise ValueError('fresh independent check path required')
    save(a.out,check_job(a.run_root,read(a.job)))
'''
    (imp/'checks.py').write_text(text)
    text=(imp/'run.py').read_text()
    text=rep(text,'remaining<2*plan[\'per_match_seconds\']+300',"remaining<len(job['cards'])*plan['per_match_seconds']+300")
    text=rep(text,'from checks import comparison,neutrality','from checks import check_job')
    text=rep(text,"save(dest/'worker_spec.json',dict(projection=projected,remaining_output_bytes=plan['uncompressed_match_cap_bytes'],\n                    match_output_cap_bytes=plan['per_match_cap_bytes']", "current=sum(p.stat().st_size for p in output.rglob('*') if p.is_file())\n                remaining_cap=job['failure_native_cap_bytes']-job['native_auxiliary_reserved_bytes']-current-2*1024**2\n                if remaining_cap<=2*1024**2:raise RuntimeError('precompression full-raw reserve exhausted')\n                save(dest/'worker_spec.json',dict(projection=projected,remaining_output_bytes=plan['uncompressed_match_cap_bytes'],\n                    match_output_cap_bytes=min(plan['per_match_cap_bytes'],remaining_cap)")
    start=text.index("        paths.sort(");end=text.index("        state['status']='matches_complete_pending_compression'",start)
    text=text[:start]+"        report=check_job(output,job);save(output/'native_checks_before_compression.json',report)\n"+text[end:]
    text=rep(text,'after=verify_pair(*paths)','after=check_job(output,job)')
    text=rep(text,"job['output_lease_bytes']-8*1024**2","job['output_lease_bytes']-job['native_auxiliary_reserved_bytes']")
    (imp/'run.py').write_text(text)
    for f in HERE.rglob('*.py'):ast.parse(f.read_text(),feature_version=(3,10))
    print('fixed policy preserved; H4/C0/A25/B26/BM comparison and multi-pair native adapters created')


if __name__=='__main__':main()
