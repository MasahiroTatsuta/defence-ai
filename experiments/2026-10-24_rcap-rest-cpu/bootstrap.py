"""初回受理4戦を変更せず、固定済み残10診断へ接続する。stdlibのみ。"""
import ast
import json
from pathlib import Path
import shutil

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FIRST=ROOT/'experiments/2026-10-23_rcap-first-cpu'


def replace(text,old,new):
    assert text.count(old)==1,(old[:100],text.count(old))
    return text.replace(old,new)


def main():
    assert not (HERE/'state.json').exists(),'preserve launched stage'
    for name in ['common.py','transport.py','platform_api.py','follow.py','recover.py','watch.py','launch.py','campaign.py','audit.py','build.py']:
        shutil.copy2(FIRST/name,HERE/name)
    shutil.copytree(FIRST/'implementation',HERE/'implementation',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copy2(FIRST/'package.json',HERE/'package.json')
    if not (HERE/'terminal_cache.json').exists():
        shutil.copy2(FIRST/'terminal_cache.json',HERE/'terminal_cache.json')
    imp=HERE/'implementation'
    text=(imp/'contract.py').read_text()
    text=replace(text,"card['seed']!=26400000 or card['color']!='Red'","card['seed'] not in (26400000,26400001,26400002) or card['color'] not in ('Red','Blue') or (card['seed'],card['color'])==(26400000,'Red')")
    text=text.replace('Rcap初回4戦','Rcap残10戦').replace('unbound initial card','unbound remaining diagnostic card')
    (imp/'contract.py').write_text(text);(imp/'build/runtime/contract.py').write_text(text)
    text=(imp/'checks.py').read_text()
    text=replace(text,"    metrics=[read(p/'metrics.json') for p in paths]","    cards=[r['card'] for r in checked]\n    if any(cards[0][k]!=cards[1][k] for k in ('seed','color','opponent','pair_id','job_id')):raise ValueError('different comparison conditions')\n    metrics=[read(p/'metrics.json') for p in paths]")
    text=replace(text,"scores.append(detail['scores']['Red'])","scores.append(detail['scores'][checked[0]['card']['color']])")
    text=replace(text,"red_scores=dict(F=scores[0],Rcap=scores[1])","focal_color=checked[0]['card']['color'],focal_scores=dict(F=scores[0],Rcap=scores[1])")
    (imp/'checks.py').write_text(text)
    text=(imp/'run.py').read_text()
    text=replace(text,"job['id'] not in ('comparison_first','neutrality')","job['id'] not in {c['job_id'] for c in plan['cards']}")
    text=text.replace('initial four only','remaining ten only')
    start=text.index("        if job['id']=='comparison_first':")
    end=text.index("        if sha(candidate)!=",start)
    text=text[:start]+"""        with tempfile.TemporaryDirectory(prefix='range_zip_rebuild_') as temp:
            package_proof=prepare(base,Path(temp),plan,binding)
        package_proof['actual_candidate_source']='initial API-recovered comparison Input'
"""+text[end:]
    text=replace(text,"                child([sys.executable","                match_started=time.monotonic()\n                child([sys.executable")
    text=replace(text,"            paths.append(dest)","            save(dest/'parent_wall.json',dict(seconds=time.monotonic()-match_started,scope='child invocation through exit and temporary worker cleanup',post_match_only=True))\n            paths.append(dest)")
    text=replace(text,"        verify_pair=comparison if job['id']=='comparison_first' else neutrality","        paths.sort(key=lambda p:read(p/'card.json')['variant']!='F')\n        verify_pair=comparison")
    (imp/'run.py').write_text(text)
    # Runner/allowlist/checkerのみを変更。worker・NN・記録・ZIP処理は初回と同一。
    text=(HERE/'campaign.py').read_text()
    text=replace(text,"state['verified_matches']==4","state['verified_matches']==10")
    text=text.replace('initial_4_recovered','remaining_10_recovered')
    text=replace(text,"len(active)<2","len(active)<spec['self_live_max']")
    text=replace(text,"elif not active and all(","elif len(active)<spec['normal_parallel'] and all(")
    (HERE/'campaign.py').write_text(text)
    text=(HERE/'launch.py').read_text()
    text=replace(text,"spec['planned_matches']==4 and spec['authorized_job_ids']==['comparison_first','neutrality']","spec['planned_matches']==10 and spec['authorized_job_ids']==['rest_%03d'%i for i in range(1,6)]")
    text=replace(text,"    gates={}","    gates=spec['inherited_input_gates'].copy()")
    text=text.replace('Freeze final R0 ZIP attempt ','Freeze Rcap remaining diagnostic attempt ')
    (HERE/'launch.py').write_text(text)
    text=(HERE/'audit.py').read_text()
    text=replace(text,"kind='comparison' if job['id']=='comparison_first' else 'neutrality'","kind='comparison'")
    text=replace(text,"    command=[sys.executable", "    ordered=sorted(job['cards'],key=lambda c:c['variant']!='F')\n    command=[sys.executable")
    text=text.replace("raw/job['cards'][0]['card_id']","raw/ordered[0]['card_id']").replace("raw/job['cards'][1]['card_id']","raw/ordered[1]['card_id']")
    start=text.index("    if job['id']=='comparison_first':")
    end=text.index("    return dict(status=",start)
    text=text[:start]+"    assert read(root/'inherited_api_gates.json')==release['gates']\n"+text[end:]
    text=text.replace("same_cpu_comparison_verified=job['id']=='comparison_first',observer_neutral=job['id']=='neutrality',nn_behavior_tolerance=0 if job['id']=='neutrality' else None","same_cpu_comparison_verified=True,observer_neutral=False,nn_behavior_tolerance=None")
    text=text.replace("role='range_initial_recovery'","role='range_remaining_recovery'")
    (HERE/'audit.py').write_text(text)
    text=(HERE/'build.py').read_text()
    start=text.index("FIRST=original_cell('FIRST')")
    end=text.index("SECOND=original_cell('SECOND')",start)
    text=text[:start]+'''FIRST=original_cell('FIRST').replace("stage='first_pair'","stage=JOB['id']").replace('fixed first normal/detail pair only','fixed remaining Rcap diagnostic pair')+\'\'\'
for key,gate in GATES.items():
    assert gate['status']=='api_and_all_files_verified' and gate['candidate_zip_sha256']==SPEC['candidate']['zip_sha256']
    found=[p.parent for p in find_inputs('/kaggle/input','native_receipt.json') if sha(p)==gate['receipt_sha256']]
    assert len(found)==1
    prior_root=found[0];prior=read(prior_root/'native_receipt.json')
    assert prior['job_id']==gate['job_id'] and prior['verified_matches']==2
    assert sha(prior_root/'evidence_inventory.json')==prior['inventory_sha256']
    for name,pin in read(prior_root/'evidence_inventory.json').items():
        f=prior_root/name;assert f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256']
    assert sha(prior_root/'run/native_checks.json')==gate['native_checks_sha256']
    if key=='comparison_initial':
        CANDIDATE=prior_root/'Rcap.zip';assert sha(CANDIDATE)==SPEC['candidate']['zip_sha256']
save(OUT/'inherited_api_gates.json',GATES)
\'\'\'
'''+text[end:]
    start=text.index('def build():')
    end=text.index('def notebook(',start)
    text=text[:start]+text[end:]
    text=replace(text,"if __name__=='__main__':build()","if __name__=='__main__':raise RuntimeError('use prepare.py')")
    (HERE/'build.py').write_text(text)
    for f in HERE.rglob('*.py'):ast.parse(f.read_text(),feature_version=(3,10))
    print('remaining stage templates created; worker/NN/hooks/ZIP/compressor unchanged')


if __name__=='__main__':main()
