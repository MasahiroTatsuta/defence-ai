"""Notebookに埋め込む部分（G2の腕・相手の展開、腕と相手の組立て、相手の選び方）を、Hostのファイルで実行して確かめる。Kaggle入力は使わない。
合格したら local_checks.json（先頭jobの前の関門）を書く。"""
import ast,base64,hashlib,json,shutil,tempfile,zipfile
from pathlib import Path
import build,make_plan
from common import HERE,ROOT,read,save,sha


def main():
    checks=[]
    fixed=read(HERE/'source_manifest.json');cfg=read(HERE/'g2_config.json');assert fixed['config']==cfg
    plan=read(HERE/'plan.json');assert plan['config']==cfg and plan['g2_config_SHA256']==sha(HERE/'g2_config.json')
    job=plan['jobs'][0];nb=Path(tempfile.mkdtemp())/'nb';build.notebook(job,nb)
    cells=read(nb/'notebook.ipynb')['cells'];first=cells[0]['source'];third=cells[2]['source']
    assert "s1_worker.py" in third and "d1_replay.py" in third and "calls.jsonl.xz" in third and "s1_check.py" in third and "op_module=select_opponent(card)" in third and "timing.json" in third
    assert "save(dest/'opponent_binding.json',LAST_OPPONENT)" in third and third.index("op_module=select_opponent(card)")<third.index("save(dest/'opponent_binding.json',LAST_OPPONENT)")
    checks.append('THIRD cell: s1_worker + check_result + d1_replay + s1_check (full rule recomputation via g2_verify), 4 MiB case cap, per-match opponent binding saved after the opponent is assembled')
    repo=Path(tempfile.mkdtemp());out=Path(tempfile.mkdtemp());helpers=Path(tempfile.mkdtemp())
    # (1) helpers と G2 source の展開
    a0=first.index('helper_blob=base64');a1=first.index("save(OUT/'fixed_G2_Source_binding.json',FIXED)")+len("save(OUT/'fixed_G2_Source_binding.json',FIXED)")
    ns=dict(HELPER_B64=base64.b64encode((HERE/'g2_helpers.zip').read_bytes()).decode(),G2_B64=base64.b64encode((HERE/'g2_source.zip').read_bytes()).decode(),FIXED=fixed,
            HELPERS=helpers,REPO=repo,OUT=out,base64=base64,hashlib=hashlib,zipfile=zipfile,Path=Path,save=lambda p,v:Path(p).write_text(json.dumps(v)))
    exec(first[a0:a1],ns)
    assert {p.name for p in helpers.iterdir()}==set(fixed['helpers_members'])
    assert set(ns['G2ARMS'])=={cfg['base'],cfg['cand']} and set(ns['G2OPPS'])==set(cfg['hunters'])
    checks.append('helpers and G2 source unpacked with SHA checks (arms: base and candidate; opponents: the consistent hunters)')
    # (2) 腕・相手の組立て：R0の13ファイル（提出ZIPから）＋追加・変更ファイル
    with zipfile.ZipFile(ROOT/'submissions/learnerr0_v120_20261112_ready.zip') as z:
        (repo/'BaseR0').mkdir()
        for n in z.namelist():(repo/'BaseR0'/n).write_bytes(z.read(n))
    s=first.index('from projection import opponent');e=first.index("state['status']='inputs_checked'",s);code=first[s:e].replace('from projection import opponent\n','')
    called=[]
    spec=fixed['G2']['base']['spec']
    ns2=dict(FIXED=fixed,REPO=repo,OUT=out,G2ARMS=ns['G2ARMS'],G2OPPS=ns['G2OPPS'],shutil=shutil,zipfile=zipfile,hashlib=hashlib,base64=base64,Path=Path,sha=sha,SPEC=spec,
             save=lambda p,v:Path(p).write_text(json.dumps(v)),opponent=lambda *a:called.append(a[-1]) or 'OpponentAgent',SOURCE=None,EXTENSION=None)
    exec(code,ns2)
    bind=json.loads((out/'arm_bindings.json').read_text());assert bind['status']=='arms_and_opponents_assembled_and_bound' and set(bind['arms'])=={cfg['base'],cfg['cand']} and bind['config']==cfg
    v2=read(ROOT/'experiments/2026-12-03_v2-screen/source_manifest.json')['V2']
    for arm in (cfg['base'],cfg['cand']):
        pins=ns2['project'](arm);got={p.name:sha(p) for p in (repo/'SubmissionAgent').iterdir()}
        assert got==pins==fixed['G2']['arms'][arm]['members_sha256']==bind['arms'][arm]['members_sha256'],arm
    # 土台は V2 の腕と同じ member、候補は g2-source の候補ZIPそのもの
    assert fixed['G2']['arms'][cfg['base']]['members_sha256']==v2['arms'][cfg['base']]['members_sha256']
    with zipfile.ZipFile(ROOT/'experiments/2026-12-03_g2-source'/(cfg['cand']+'_candidate.zip')) as zz:
        assert {n:hashlib.sha256(zz.read(n)).hexdigest() for n in zz.namelist()}==fixed['G2']['arms'][cfg['cand']]['members_sha256']
    if cfg['base']=='L1':
        with zipfile.ZipFile(ROOT/'experiments/2026-11-26_l1-source/L1_candidate.zip') as zz:
            assert {n:hashlib.sha256(zz.read(n)).hexdigest() for n in zz.namelist()}==fixed['G2']['arms']['L1']['members_sha256']
    else:
        with zipfile.ZipFile(ROOT/'submissions/learnerr0_s3_v120_20261202_experimental.zip') as zz:
            s3={n:hashlib.sha256(zz.read(n)).hexdigest() for n in zz.namelist()}
        g=fixed['G2']['arms']['S3G']['members_sha256'];assert {n for n in g if g[n]!=s3.get(n)}=={'s1_arm.py'} and set(g)==set(s3)
        assert fixed['G2']['arms']['S3G']['flags']['GUARD_AFTER_S']==0.0
    fl=fixed['G2']['arms'][cfg['cand']]['flags'];assert fl['GUARD_HOLD_ALTITUDE_M']==12000.0 and fl['GUARD_STATION'] is True
    assert {k:v for k,v in fl.items() if k!='GUARD_HOLD_ALTITUDE_M'}=={k:v for k,v in read(ROOT/'experiments/2026-12-03_g2-source/candidate_manifest.json')['arms'][cfg['cand']]['flags'].items() if k!='GUARD_HOLD_ALTITUDE_M'}|{'STRIKERS':1}
    checks.append('base and candidate assembled from the R0 13 files plus own files; base members equal the V2 arm %s, candidate members equal the g2-source %s candidate ZIP'%(cfg['base'],cfg['cand']))
    # (3) 相手：速攻型（V2と同じ member）、H（土台）、B26/A25（projection.opponent）
    for o in cfg['hunters']:
        m=ns2['select_opponent'](dict(opponent=o,block='G',variant=cfg['cand']));assert m=='OpponentAgent'
        got={p.name:sha(p) for p in (repo/m).iterdir() if p.is_file()}
        assert got==fixed['G2']['opponents'][o]['members_sha256']==v2['opponents'][o]['members_sha256'] and ns2['LAST_OPPONENT']==dict(opponent=o,members_sha256=got)
    m=ns2['select_opponent'](dict(opponent=cfg['base'],block='H',variant=cfg['cand']));got={p.name:sha(p) for p in (repo/m).iterdir() if p.is_file()}
    assert got==fixed['G2']['arms'][cfg['base']]['members_sha256'] and ns2['LAST_OPPONENT']==dict(opponent=cfg['base'],members_sha256=got)
    for o in ('B26','A25'):
        assert ns2['select_opponent'](dict(opponent=o,block='G',variant=cfg['cand']))=='OpponentAgent' and called[-1]==o
        assert ns2['LAST_OPPONENT']==dict(opponent=o,members_sha256=spec['bindings']['opponents'][o]['members_sha256'])
    for bad in (dict(opponent='S3',block='G',variant=cfg['cand']),dict(opponent=cfg['base'],block='G',variant=cfg['cand']),dict(opponent=cfg['base'],block='H',variant=cfg['base']),
                dict(opponent='BMF',block='G',variant=cfg['cand'])):
        try:ns2['select_opponent'](bad);raise SystemExit('unexpected opponent accepted: %r'%bad)
        except (AssertionError,KeyError):pass
    checks.append('opponents: hunters %s with V2 members, H opponent = base members, B26/A25 via the S3-exploration projection; others rejected'%(list(cfg['hunters']),))
    # (4) カード・判定式：make_plan の組と verify の組が同じ、judge.py の SHA と検査
    import verify
    for j in plan['jobs']:verify.job_structure(j,cfg)
    import analyze,subprocess
    assert analyze.JUDGE_SHA256 and sha(ROOT/'experiments/2026-12-03_g2-design/judge.py')==analyze.JUDGE_SHA256==fixed['judge']['SHA256']
    subprocess.run(['python3','-B','test_judge.py'],cwd=ROOT/'experiments/2026-12-03_g2-design',check=True,capture_output=True)
    checks.append('cards of all %d jobs match the independent job_structure; judge.py SHA fixed and its tests pass'%len(plan['jobs']))
    save(HERE/'local_checks.json',dict(status='passed',checks=checks,source_manifest_SHA256=sha(HERE/'source_manifest.json'),g2_config_SHA256=sha(HERE/'g2_config.json')))
    print('G2 local checks passed:',len(checks))

if __name__=='__main__':main()
