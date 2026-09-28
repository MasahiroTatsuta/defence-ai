"""保存版8の16完走を照合し、反復除外の記述値を独立集計。原本を変更せず保存する。標準ライブラリのみ。"""
import ast
from collections import Counter
import math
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
from check_outputs import check_outputs,check_anchor,check_pair
from compare_results import pair_check
from analyze import analyze


def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def codes(nb):return [ast.dump(ast.parse(''.join(c['source']))) for c in nb['cells'] if c['cell_type']=='code']
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def main(source,listing):
    raw,=(source/'files').glob('shot_threshold_*')
    meta,state=read(source/'kernel-metadata.json'),read(raw/'summary.json')
    assert meta['ref']=='masahirotatsuta/defence-ai5' and meta['currentVersionNumber']==8
    assert meta['enableGpu'] is False and meta['enableInternet'] is False
    assert meta['kernelDataSources']==['masahirotatsuta/defence-ai4']
    baseline=json.loads(subprocess.check_output(['git','show','f5b1344:kaggle_nb/notebooks/shot_threshold_diagnostics.ipynb'],cwd=ROOT))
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
    assert state['status']=='shot_complete_pending_recovery' and state['error_matches']==0 and state['active_match'] is None
    assert state['planned_matches']==16 and state['baseline_checks']==[True]*8 and diag['diagnostic_revision']==2
    assert len(state['network_check']['probes'])==2 and all(p['reachable'] is False for p in state['network_check']['probes'])
    assert [[r['variant'],r['seed'],r['color'],r['repeat']] for r in state['matches']]==diag['schedule']
    assert len(state['matches'])==16 and state['elapsed_seconds']<3*3600
    rows=[];first_calls=[]
    for row in state['matches']:
        dest=raw/row['directory'];checked=check_result(dest,row['color']);checked.update(check_outputs(dest,row))
        assert all(row[k]==v for k,v in checked.items())
        assert row['elapsed_seconds']<600 and row['opponent']=='H4'
        metrics=read(dest/'metrics.json');assert metrics['action_failures']==[] and metrics['includes_first_model_load']
        for team in ('Red','Blue'):
            wall,cpu=metrics['team_action_seconds'][team],metrics['team_action_cpu_seconds'][team]
            assert len(wall)==len(cpu)==checked['trace']['steps']
            assert all(math.isfinite(t) and 0<=t<3 for t in wall)
            assert all(math.isfinite(t) and t>=0 for t in cpu)
        first_calls.append(dict(directory=row['directory'],wall=metrics['team_action_seconds'][row['color']][0],cpu=metrics['team_action_cpu_seconds'][row['color']][0]))
        if row['variant']=='A':
            assert check_anchor(dest,diag['baseline'][f"{row['seed']}_{row['color']}"])
            old=ARCHIVE/f"matches/evaluation_A_{row['seed']}_{row['color']}"
            for n in ('trace.jsonl.gz','decisions.jsonl.gz'):
                with gzip.open(dest/n,'rb') as a,gzip.open(old/n,'rb') as b:assert a.read()==b.read()
        rows.append(dict(directory=row['directory'],variant=row['variant'],seed=row['seed'],repeat=row['repeat'],**checked))
    assert len(state['reproducibility'])==8 and all(p['matched'] for p in state['reproducibility'])
    assert len(state['initial_pairs'])==8 and all(p['matched'] for p in state['initial_pairs'])
    for seed in diag['seeds']:
        for color in ('Red','Blue'):
            for v in ('A','D'):
                assert pair_check(raw/f'matches/{v}_{seed}_{color}_0',raw/f'matches/{v}_{seed}_{color}_1')['matched']
            for repeat in (0,1):assert check_pair(raw/f'matches/A_{seed}_{color}_{repeat}',raw/f'matches/D_{seed}_{color}_{repeat}')
    analysis=read(raw/'analysis.json');assert analysis==analyze(state,diag) and analysis['complete']
    # Notebookの集計関数から独立して、原本を検査した行だけを再集計。SEは計算しない。
    groups={}
    for v in ('A','D'):
        selected=[r for r in rows if r['variant']==v and r['repeat']==0];assert len(selected)==4
        g=dict(unique_conditions=4,outcomes=dict(Counter(r['outcome'] for r in selected)),
            descriptive_mean=math.fsum(r['score'] for r in selected)/4,
            fire_commands=sum(r['own_fire_commands'] for r in selected),missiles_fired=sum(r['own_missiles_fired'] for r in selected),
            remaining_missiles_alive=sum(r['own_remaining_missiles_alive'] for r in selected),
            fighter_losses=sum(4-r['own_fighters_alive'] for r in selected),escort_losses=sum(not r['own_escort_alive'] for r in selected),
            changed_actions=sum(r['decision']['changed_actions'] for r in selected))
        for k,val in g.items():
            if k=='descriptive_mean':assert math.isclose(val,analysis['groups'][v][k],abs_tol=1e-12)
            else:assert val==analysis['groups'][v][k]
        groups[v]=g
    pairs=[]
    for seed in diag['seeds']:
        for color in ('Red','Blue'):
            a,d=[next(r for r in rows if (r['seed'],r['color'],r['variant'],r['repeat'])==(seed,color,v,0)) for v in ('A','D')]
            fields=('score','outcome','own_fire_commands','own_missiles_fired','own_remaining_missiles_alive','own_fighters_alive','own_escort_alive')
            pairs.append(dict(seed=seed,color=color,A={k:a[k] for k in fields},D={k:d[k] for k in fields},score_difference=d['score']-a['score']))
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
    report=dict(run=raw.name,kaggle_version=8,status='recovered_complete',original_status=state['status'],
        completed_matches=16,error_matches=0,candidate_matches=8,unique_conditions_per_variant=4,
        elapsed_seconds=state['elapsed_seconds'],max_team_action_seconds=max(r['max_team_action_seconds'] for r in rows),
        peak_rss_bytes=max(r['peak_rss_bytes'] for r in rows),physical_steps=sum(r['trace']['steps'] for r in rows),
        policy_calls=sum(r['decision']['policy_calls'] for r in rows),
        checks=['actual revision 2 Notebook/helper/source/weight/environment hashes matched version 8',
            'all 16 results/gates/action masks/missiles/ammo/time/CPU/RSS passed; no action failures',
            'A8 decompressed physical/decision logs match version 6; 8 repeat and 8 initial A/D pairs match',
            'independent repeat-excluded descriptive aggregation matches original analysis'],
        groups=groups,paired_conditions=pairs,first_calls=first_calls,
        decision='do_not_adopt_this_fixed_threshold_candidate',
        note='選定済み4条件の診断。SE/一般性能差の断定なし。旧2敗を勝利にできず旧1勝が敗戦。現行/ZIP維持。初回遅延の恒久解消は未確認。',
        matches=rows)
    save(out/'recovery_analysis.json',report)
    save(out/'recovery.json',dict(retrieved_on='2026-09-28',kernel=meta['ref'],kaggle_version=8,baseline_commit='f5b1344',
        original_output_files=len(entries),archived_output_files=len(originals),extra_files=4,
        zip_reference='submissions/'+spec['zip_name'],zip_sha256=spec['zip_sha256'],
        note='API出力のZIPは重複取得せず、実行時SHAと全展開内容を既存固定ZIPに照合。署名URLは/tmpのみ。',
        sha256={str(p.relative_to(out)):sha(p) for p in sorted(archived)}))
    print(json.dumps({k:v for k,v in report.items() if k not in ('matches','first_calls','paired_conditions')},ensure_ascii=False,indent=2))
    print('archived originals:',len(archived))


if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
