"""保存版7の失敗と3完走を照合。原本を変更せず保存する。標準ライブラリのみ。"""
import ast
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ARCHIVE=ROOT/'experiments/2026-09-26_evasion-confirmation/recovered/evasion_confirm_20260926T120911Z_cc2803'
sys.path.append(str(ARCHIVE/'helpers'))
from check_result import check_result
from check_outputs import check_outputs,check_anchor
from analyze import analyze


def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def codes(nb):return [ast.dump(ast.parse(''.join(c['source']))) for c in nb['cells'] if c['cell_type']=='code']
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def main(source,listing):
    raw,=(source/'files').glob('shot_threshold_*')
    meta,state=read(source/'kernel-metadata.json'),read(raw/'summary.json')
    assert meta['ref']=='masahirotatsuta/defence-ai5' and meta['currentVersionNumber']==7
    assert meta['enableGpu'] is False and meta['enableInternet'] is False
    assert meta['kernelDataSources']==['masahirotatsuta/defence-ai4']
    baseline=json.loads(subprocess.check_output(['git','show','57dafd6:kaggle_nb/notebooks/shot_threshold_diagnostics.ipynb'],cwd=ROOT))
    assert codes(read(source/'defence-ai5.ipynb'))==codes(baseline)
    values={}
    for node in ast.parse(''.join(baseline['cells'][1]['source'])).body:
        if isinstance(node,ast.Assign):
            for t in node.targets:
                if isinstance(t,ast.Name) and t.id in ('SPEC','HELPER_FILES','DIAG_SPEC','DIAG_FILES'):values[t.id]=ast.literal_eval(node.value)
    spec,diag=values['SPEC'],values['DIAG_SPEC']
    assert read(raw/'diagnostic_spec.json')==state['diagnostic']==diag
    for n,text in dict(values['HELPER_FILES'],**values['DIAG_FILES']).items():assert (raw/'helpers'/n).read_bytes()==text.encode(),n
    for n,h in diag['helper_sha256'].items():assert sha(raw/'helpers'/n)==h,n
    for n,h in spec['base_files'].items():assert sha(raw/'payload'/n)==h,n
    for n,h in spec['agent_files'].items():assert sha(raw/'payload/eval/SubmissionAgent'/n)==h,n
    for p in (ROOT/'submissions'/spec['zip_name'],Path.home()/'Desktop'/spec['zip_name']):assert sha(p)==spec['zip_sha256']==state['zip_sha256']
    with zipfile.ZipFile(ROOT/'submissions'/spec['zip_name']) as z:
        assert set(z.namelist())==set(spec['agent_files'])
        for n in z.namelist():assert z.read(n)==(raw/'payload/eval/SubmissionAgent'/n).read_bytes()
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3'
    assert read(raw/'bundle_manifest.json')==read(prep/'submission_runtime_bundle/bundle_manifest.json')
    assert read(raw/'environment.json')==read(prep/'environment.json')
    assert (raw/'installed_packages.txt').read_bytes()==(prep/'installed_packages.txt').read_bytes()
    assert state['status']=='failed' and state['error_matches']==1 and state['active_match']=='A_26092604_Blue_1'
    assert state['planned_matches']==16 and state['baseline_checks']==[True]*3
    assert all(p['reachable'] is False for p in state['network_check']['probes'])
    assert [[r['variant'],r['seed'],r['color'],r['repeat']] for r in state['matches']]==diag['schedule'][:3]
    rows=[]
    for row in state['matches']:
        dest=raw/row['directory'];checked=check_result(dest,row['color']);checked.update(check_outputs(dest,row))
        assert all(row[k]==v for k,v in checked.items())
        assert check_anchor(dest,diag['baseline'][f"{row['seed']}_{row['color']}"])
        old=ARCHIVE/f"matches/evaluation_A_{row['seed']}_{row['color']}"
        for n in ('trace.jsonl.gz','decisions.jsonl.gz'):
            with gzip.open(dest/n,'rb') as a,gzip.open(old/n,'rb') as b:assert a.read()==b.read()
        rows.append(dict(directory=row['directory'],**checked))
    assert read(raw/'analysis.json')==analyze(state,diag) and read(raw/'analysis.json')['decision']=='pending'
    failed=raw/'matches'/state['active_match'];metrics=read(failed/'metrics.json')
    trace,decision=read(failed/'trace_manifest.json'),read(failed/'decision_manifest.json')
    assert not trace['completed'] and trace['steps']==0 and trace['frames']==1
    assert not decision['completed'] and decision['frames']==decision['policy_calls']==0
    assert len(metrics['team_action_seconds']['Blue'])==1
    elapsed=metrics['team_action_seconds']['Blue'][0];assert 3<=elapsed<3.1
    assert metrics['peak_rss_bytes']<7.5*1024**3 and len(metrics['cpu_affinity'])<=4
    assert not (failed/'0/validation_results.json').exists()
    assert 'TimeOut' in (failed/'match.log').read_text() and "KeyError: 'Blue_0_4:Agent_0:Policy_0'" in (failed/'match.log').read_text()
    reference=raw/'matches/A_26092604_Blue_0'
    assert (failed/'rng_initial.json').read_bytes()==(reference/'rng_initial.json').read_bytes()
    assert read(failed/'initial_config.json')==read(reference/'initial_config.json')
    assert trace['initial_state_sha256']==read(reference/'trace_manifest.json')['initial_state_sha256']
    originals=[p for p in raw.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    entries=[f for f in read(listing)['files'] if f['fileName'].startswith(raw.name+'/') and '/__pycache__/' not in f['fileName']]
    expected={f['fileName'] for f in entries if not f['fileName'].endswith('.zip')}
    assert {raw.name+'/'+str(p.relative_to(raw)) for p in originals}==expected
    extras=[source/n for n in ('defence-ai5.ipynb','kernel-metadata.json','kernel-log.json','kernel-log.txt')]
    out=HERE/'recovered'/raw.name;out.mkdir(parents=True,exist_ok=True);archived=[]
    for p in originals+extras:
        if p.suffix not in ('.gz','.pth'):assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}',p.read_bytes())
        dest=out/p.relative_to(raw) if p in originals else out/p.name
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists():assert sha(dest)==sha(p)
        else:shutil.copy2(p,dest)
        archived.append(dest)
    report=dict(run=raw.name,kaggle_version=7,status='failed',completed_matches=3,error_matches=1,candidate_matches=0,
        elapsed_seconds=state['elapsed_seconds'],failed_match=state['active_match'],failed_team_action_seconds=elapsed,
        failed_rss_bytes=metrics['peak_rss_bytes'],failed_steps=0,
        completed_initial_action_seconds=[read(raw/r['directory']/'metrics.json')['team_action_seconds'][r['color']][0] for r in state['matches']],
        checks=['actual Notebook/helper/source/weight/environment hashes matched version 7',
            'all three completed matches match version 6 decompressed physical and decision logs',
            'failed first-call match has identical initial state/config/RNG to completed Blue repeat',
            '3 second timeout precedes fallback random action and missing decision KeyError; no D execution'],
        interpretation='初回チーム行動が3秒で中断。最初のPolicyが戻る前。モデル構築/ロード/推論のどこかは現ログでは未確定。',
        decision='incomplete_no_performance_conclusion',matches=rows)
    save(out/'recovery_analysis.json',report)
    save(out/'recovery.json',dict(retrieved_on='2026-09-27',kernel=meta['ref'],kaggle_version=7,baseline_commit='57dafd6',
        original_output_files=len(entries),archived_output_files=len(originals),extra_files=4,
        zip_reference='submissions/'+spec['zip_name'],zip_sha256=spec['zip_sha256'],
        note='API出力のZIPは重複取得せず、実行時SHAと全展開内容を既存固定ZIPに照合。署名URLは/tmpのみ。',
        sha256={str(p.relative_to(out)):sha(p) for p in sorted(archived)}))
    print(json.dumps({k:v for k,v in report.items() if k!='matches'},ensure_ascii=False,indent=2))
    print('archived originals:',len(archived))


if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
