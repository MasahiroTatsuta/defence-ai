"""全回収・選択ゲート確定後に同一bytesのready ZIPを提出置場とDesktopへ出力。"""
import ast,hashlib,json,shutil,zipfile
from datetime import datetime
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp

def baseline_audit():
    old=ROOT/'experiments/2026-10-22_r0-final-zip';proof=read(old/'completion.json')
    assert proof['status']=='submission_zip_offline_verified' and proof['verified_matches']==7 and proof['canonical_match_errors']==0
    assert proof['all_required_functions_actual_policy_verified'] and proof['actual_zip_bytes_equal_local_desktop_and_after_matches']
    audited=[]
    for row in proof['canonical']:
        a=old/row['attempt'];arc=a/'job01/recovered';inv=read(arc/'inventory.json');r=read(a/'job01/recovery_report.json')
        assert sha(a/'job01/recovery_report.json')==row['report_sha256'] and r['submission_zip_offline_verified_for_assigned_cards'] and r['zip_sha256']==proof['package']['zip_sha256']
        assert {str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p!=arc/'inventory.json'}==set(inv)
        for n,pin in inv.items():assert (arc/n).stat().st_size==pin['bytes'] and sha(arc/n)==pin['sha256']
        m=read(arc/'metadata.json');assert m['isPrivate'] and all(not m[k] for k in ('enableGpu','enableTpu','enableInternet')) and m['currentVersionNumber']==1 and m['dockerImage']==read(a/'spec.json')['docker_image'] and read(arc/'status.json')['status']=='complete'
        def codes(p):return [ast.dump(ast.parse(''.join(c['source']))) for c in read(p)['cells'] if c['cell_type']=='code']
        assert len(codes(arc/'notebook.ipynb'))==4 and codes(arc/'notebook.ipynb')==codes(a/'notebook.ipynb')
        audited.append(dict(attempt=row['attempt'],verified_matches=row['verified_matches'],inventory_sha256=sha(arc/'inventory.json')))
    assert sum(a['verified_matches'] for a in audited)==7
    return proof,audited

def export(arm,reason):
    assert arm in ('R0','Pmix')
    if arm=='R0':
        old,audits=baseline_audit();source=ROOT/'submissions/learnerr0_e30_20261028_ready.zip';expected=old['package']['zip_sha256'];name='learnerr0_e30_'+datetime.now().strftime('%Y%m%d')+'_ready.zip';gate=str((HERE/'selection.json').relative_to(ROOT));actual_seven=0
    else:
        proof=read(ROOT/'experiments/2026-11-04_pmix-final-zip/completion.json');assert proof['status']=='submission_zip_offline_verified' and proof['verified_matches']==7 and proof['canonical_match_errors']==0
        assert proof['actual_zip_bytes_equal_local_desktop_and_after_matches'] and proof['saved_cpu_private_offline_metadata_verified'] and proof['all_required_functions_actual_policy_verified']
        assert read(HERE/'performance_confirmation.json')['performance_confirmed_candidate']
        source=ROOT/proof['package']['path'];expected=proof['package']['zip_sha256'];name='learnerpmix_e3h_'+datetime.now().strftime('%Y%m%d')+'_ready.zip';gate='experiments/2026-11-04_pmix-final-zip/completion.json';audits=proof['canonical'];actual_seven=7
    assert sha(source)==expected
    with zipfile.ZipFile(source) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==13 and all(Path(n).name==n for n in z.namelist())
        functions={n.name for n in ast.parse(z.read('__init__.py')).body if isinstance(n,ast.FunctionDef)};assert {'getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy'}<=functions
        for n in z.namelist():
            if n.endswith('.py'):ast.parse(z.read(n),feature_version=(3,10))
    dest=ROOT/'submissions'/name;desktop=Path.home()/'Desktop'/name
    for p in (dest,desktop):
        if p.exists():assert sha(p)==expected
        else:shutil.copy2(source,p)
    assert sha(dest)==sha(desktop)==expected and dest.stat().st_size<64000000
    result=dict(status='selected_zip_ready',route='Pmix',selected_arm=arm,selection_reason=reason,package=dict(path=str(dest),desktop_path=str(desktop),bytes=dest.stat().st_size,sha256=expected),actual_seven_matches_new=actual_seven,prior_seven_inherited_by_exact_bytes=arm=='R0',seven_match_audits=audits,selection_proof=gate,competition_submission=False,at=stamp())
    save(HERE/'zip_readiness.json',result)
    log=ROOT/'submissions/log.md';line='| '+datetime.now().strftime('%Y-%m-%d')+' | '+name+' | '+str(HERE.relative_to(ROOT))+' / '+arm+'・本学習後の事前固定ゲートによる選択。'+reason+'。実ZIP CPU/offline検査済み、Desktop同一SHA、未提出。 | — |\n'
    if line not in log.read_text():
        with log.open('a') as f:f.write(line)
    return result
