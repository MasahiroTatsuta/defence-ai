"""Notebookに埋め込む部分（HGの腕・相手の展開、腕の組立てと提出ZIPの再現、相手の選び方）を、Hostのファイルで実行して確かめる。Kaggle入力は使わない。
腕の定数がKaggle側のprobeの期待値（helpers/s1_probe.py の EXPECTED_FLAGS）と一致すること、判定式・規則検査器・候補の手元検査の合格も確かめる。
合格したら local_checks.json（先頭jobの前の関門）を書く。"""
import ast,base64,hashlib,json,shutil,subprocess,tempfile,zipfile
from pathlib import Path
import build,make_plan
from common import HERE,ROOT,read,save,sha
import verify


def main():
    checks=[]
    fixed=read(HERE/'source_manifest.json');opp=read(HERE/'hg_opponents.json');plan=read(HERE/'plan.json')
    job=plan['jobs'][0];nb=Path(tempfile.mkdtemp())/'nb';build.notebook(job,nb)
    cells=read(nb/'notebook.ipynb')['cells'];first=cells[0]['source'];third=cells[2]['source']
    assert "s1_worker.py" in third and "d1_replay.py" in third and "calls.jsonl.xz" in third and "s1_check.py" in third and "op_module=select_opponent(card)" in third and "timing.json" in third
    assert "save(dest/'opponent_binding.json',LAST_OPPONENT)" in third and third.index("op_module=select_opponent(card)")<third.index("save(dest/'opponent_binding.json',LAST_OPPONENT)")
    assert third.index('s1_check.py')<third.index("timing.json") and '<=4*1024**2' in third
    checks.append('THIRD cell: s1_worker + check_result + d1_replay + s1_check (full rule recomputation via l2_verify / hg_verify: per-fighter trigger replay, early L1 and the guard altitude hold), 4 MiB case cap, per-match opponent binding saved after the opponent is assembled')
    repo=Path(tempfile.mkdtemp());out=Path(tempfile.mkdtemp());helpers=Path(tempfile.mkdtemp())
    # (1) helpers と HG source の展開（S1Code は空のpackage）
    a0=first.index('helper_blob=base64');a1=first.index("save(OUT/'hg_opponents.json',OPPONENTS_SPEC)")+len("save(OUT/'hg_opponents.json',OPPONENTS_SPEC)")
    ns=dict(HELPER_B64=base64.b64encode((HERE/'hg_helpers.zip').read_bytes()).decode(),HG_B64=base64.b64encode((HERE/'hg_source.zip').read_bytes()).decode(),FIXED=fixed,OPPONENTS_SPEC=opp,
            HELPERS=helpers,REPO=repo,OUT=out,base64=base64,hashlib=hashlib,zipfile=zipfile,Path=Path,save=lambda p,v:Path(p).write_text(json.dumps(v)))
    exec(first[a0:a1],ns)
    assert {p.name for p in helpers.iterdir()}==set(fixed['helpers_members'])
    for n,h in fixed['helpers_members'].items():assert sha(HERE/'helpers'/n)==h,n   # 凍結した helpers は手元の helpers と同じbytes
    assert sorted(p.name for p in (repo/'S1Code').iterdir())==['__init__.py']
    assert {'s1_check.py','hg_verify.py','hg_reference.py','g2_verify.py','g2_reference.py','l1_reference.py','l2_verify.py','s1_probe.py'}<=set(fixed['helpers_members']) and not {'rc_verify.py','rc_reference.py','ev1_verify.py','e2_verify.py','evf_verify.py','pd_verify.py','pd_reference.py'}&set(fixed['helpers_members'])
    assert set(ns['HGARMS'])=={'L2','HGL'} and set(ns['HGOPPS'])=={'HS3','HK2'}
    checks.append('helpers (s1_check, hg_verify, hg_reference, g2_verify, l2_verify, s1_probe) and HG source unpacked with SHA checks; S1Code is an empty package; arms L2/HGL, hunters HS3/HK2')
    # (2) 腕の組立て：R0の13ファイル（提出ZIPから）＋各腕の追加・変更ファイル
    with zipfile.ZipFile(ROOT/'submissions/learnerr0_v120_20261112_ready.zip') as z:
        (repo/'BaseR0').mkdir()
        for n in z.namelist():(repo/'BaseR0'/n).write_bytes(z.read(n))
    with zipfile.ZipFile(ROOT/'zip_data/simulator_dist_v1.2.0.zip') as z:
        (repo/'Agents/BenchMark').mkdir(parents=True)
        for n in ('__init__.py','args.json','config.json'):(repo/'Agents/BenchMark'/n).write_bytes(z.read('Agents/BenchMark/'+n))
    s=first.index('from projection import opponent');e=first.index("state['status']='inputs_checked'",s);code=first[s:e].replace('from projection import opponent\n','')
    called=[];spec=fixed['HG']['base']['spec']
    def fake_opponent(*a):
        called.append(a[-1]);return 'Agents/BenchMark' if a[-1]=='BenchMark' else 'OpponentAgent'
    ns2=dict(FIXED=fixed,OPPONENTS_SPEC=opp,REPO=repo,OUT=out,HGARMS=ns['HGARMS'],HGOPPS=ns['HGOPPS'],shutil=shutil,zipfile=zipfile,hashlib=hashlib,base64=base64,Path=Path,sha=sha,SPEC=spec,
             save=lambda p,v:Path(p).write_text(json.dumps(v)),opponent=fake_opponent,SOURCE=None,EXTENSION=None)
    exec(code,ns2)
    bind=json.loads((out/'arm_bindings.json').read_text());assert bind['status']=='arms_and_opponents_assembled_and_bound' and set(bind['arms'])==set(build.ARMS)=={'L2','HGL'}
    for arm in build.ARMS:
        pins=ns2['project'](arm);got={p.name:sha(p) for p in (repo/'SubmissionAgent').iterdir()}
        with zipfile.ZipFile(ROOT/build.SOURCES[arm]['path']) as zz:want={n:hashlib.sha256(zz.read(n)).hexdigest() for n in zz.namelist()}
        assert got==pins==want==fixed['HG']['arms'][arm]['members_sha256'],arm
        b=bind['arms'][arm];assert b['members_sha256']==want
        if build.SOURCES[arm]['submitted']:assert b['rebuilt_equals_submitted_zip'] and b['rebuilt_zip_sha256']==sha(ROOT/build.SOURCES[arm]['path'])==fixed['HG']['arms'][arm]['zip_sha256'],arm
        else:assert fixed['HG']['arms'][arm]['zip_sha256']==sha(ROOT/build.SOURCES[arm]['path']),arm
    assert [a for a in build.ARMS if build.SOURCES[a]['submitted']]==['L2']
    assert sha(ROOT/build.SOURCES['L2']['path'])=='42157d50946da9f0e9930f3e623acd6e4e9945fbaf7070bcc317e772bdd97bc4'
    assert sha(ROOT/build.SOURCES['HGL']['path'])==read(ROOT/'experiments/2026-12-08_hg-source/candidate_manifest.json')['arms']['HGL']['sha256']
    l2m=fixed['HG']['arms']['L2']['members_sha256'];evm=fixed['HG']['arms']['HGL']['members_sha256']
    assert l2m['R8ContestPyAgentSample01.py']==evm['R8ContestPyAgentSample01.py'] and l2m['model.pth']==evm['model.pth']   # Agent本体・重みは同一bytes
    checks.append('L2 and HGL assembled from the R0 13 files plus own files equal their ZIP members; L2 rebuilds to the exact submission ZIP SHA (42157d50…); HGL equals the hg-source candidate ZIP; agent file and weights identical')
    # 腕の定数：Kaggle側のprobeの期待値（EXPECTED_FLAGS）と、各腕の凍結した s1_arm.py の定数が一致する（probeは一致しなければ試合中に止まる）
    tree=ast.parse((HERE/'helpers/s1_probe.py').read_text());env={}
    for n in tree.body:
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('ARM_STRIKERS','ARM_FLAGS','_Q1','EXPECTED_FLAGS','CHANGEABLE'):
            exec(compile(ast.Module(body=[n],type_ignores=[]),'s1_probe','exec'),env)
    f=fixed['HG']['arms']
    for arm in build.ARMS:
        assert {k:f[arm]['flags'].get(k) for k in env['ARM_FLAGS']}==env['EXPECTED_FLAGS'][arm],arm
        assert f[arm]['strikers']==env['ARM_STRIKERS'][arm]==1 and set(f[arm]['flags'])-set(env['ARM_FLAGS'])=={'STRIKERS'},arm
    assert f['HGL']['flags']==dict(f['L2']['flags'],RAID_GUARD=True) and f['L2']['flags']['GUARD_AFTER_S']==630.0 and 'RAID_GUARD' not in f['L2']['flags']
    assert env['CHANGEABLE']=={'L2':('turn','target'),'HGL':('turn','target','pitch')}
    checks.append('arm constants parsed from each frozen s1_arm.py equal the probe expectations; HGL = L2 + RAID_GUARD')
    # (3) 相手：速攻型（V2と同じ member）、BMR（配布BenchMarkの設定ファイルの置き換え）、H（L2）、B26/A25（projection.opponent）
    v2=read(ROOT/'experiments/2026-12-03_v2-screen/source_manifest.json')['V2']
    for o in ('HS3','HK2'):
        m=ns2['select_opponent'](dict(opponent=o,block='G',variant='HGL'));assert m=='OpponentAgent'
        got={p.name:sha(p) for p in (repo/m).iterdir() if p.is_file()}
        assert got==fixed['HG']['opponents'][o]['members_sha256']==v2['opponents'][o]['members_sha256'] and ns2['LAST_OPPONENT']==dict(opponent=o,members_sha256=got)
    with zipfile.ZipFile(ROOT/'zip_data/simulator_dist_v1.2.0.zip') as z:cfg=json.loads(z.read('Agents/BenchMark/config.json'))
    v1=read(ROOT/'experiments/2026-12-03_v1-screen/v1_opponents.json')
    assert opp['overrides']=={'BMR':v1['overrides']['BMR']} and opp['members_sha256']=={'BMR':v1['members_sha256']['BMR']} and opp['base_members_sha256']==v1['base_members_sha256']
    m=ns2['select_opponent'](dict(opponent='BMR',block='G',variant='HGL'));folder=repo/m
    assert m=='OpponentAgent' and {p.name:sha(p) for p in folder.iterdir() if p.is_file()}==opp['members_sha256']['BMR'] and ns2['LAST_OPPONENT']==dict(opponent='BMR',members_sha256=opp['members_sha256']['BMR'])
    conf=json.loads((folder/'config.json').read_text());kind=json.loads((folder/'args.json').read_text())['type']
    assert kind=='Random' and conf[kind]==cfg['Random']==verify.expected_bmr_config()
    m=ns2['select_opponent'](dict(opponent='L2',block='H',variant='HGL'));got={p.name:sha(p) for p in (repo/m).iterdir() if p.is_file()}
    assert got==fixed['HG']['arms']['L2']['members_sha256'] and ns2['LAST_OPPONENT']==dict(opponent='L2',members_sha256=got)
    for o in ('B26','A25'):
        assert ns2['select_opponent'](dict(opponent=o,block='G',variant='HGL'))=='OpponentAgent' and called[-1]==o
        assert ns2['LAST_OPPONENT']==dict(opponent=o,members_sha256=spec['bindings']['opponents'][o]['members_sha256'])
    for bad in (dict(opponent='S3',block='G',variant='HGL'),dict(opponent='L2',block='G',variant='HGL'),dict(opponent='L2',block='H',variant='L2'),
                dict(opponent='BMF',block='G',variant='HGL'),dict(opponent='G2H',block='H',variant='HGL')):
        try:ns2['select_opponent'](bad);raise SystemExit('unexpected opponent accepted: %r'%bad)
        except (AssertionError,KeyError):pass
    checks.append('opponents: HS3/HK2 with V2 members, BMR = distributed BenchMark with args type Random (V1/V3 bytes), H opponent = L2 members, B26/A25 via the projection; others rejected')
    # (4) カード・判定式：make_plan の組と verify の組が同じ、judge.py の SHA と検査
    for j in plan['jobs']:verify.job_structure(j)
    from stage import PHASE,PREVIOUS   # 追試（12/08）：前段の関門は段階ごと（探索＝V3の経路、追試＝HG探索の判定）
    assert plan['hg_seed_binding_SHA256']==sha(HERE/'hg_seed_binding.json')==fixed['seed_binding_SHA256']
    assert plan['previous_gate']['SHA256']==sha(ROOT/PREVIOUS['path']) and plan['previous_gate']['value'] in PREVIOUS['allowed']
    if PHASE=='exploration':assert plan['previous_gate']['value']=='G2H_collapses'
    import analyze
    assert analyze.JUDGE_SHA256 and sha(ROOT/'experiments/2026-12-08_hg-design/judge.py')==analyze.JUDGE_SHA256==fixed['judge']['SHA256']
    assert sha(ROOT/'experiments/2026-12-08_hg-design/design.md')==fixed['design']['SHA256']
    subprocess.run(['python3','-B','test_judge.py'],cwd=ROOT/'experiments/2026-12-08_hg-design',check=True,capture_output=True)
    checks.append('cards of all %d jobs match the independent job_structure; seed binding and V3 route gate fixed; judge.py and design.md SHA fixed and test_judge.py passes'%len(plan['jobs']))
    # (5) 規則検査器と候補の手元検査：check_test.json・hg-source の2つの検査が合格し、helpers の検査器は検査したbytesと同じ
    ct=read(HERE/'check_test.json');assert ct['status']=='passed' and len(ct['hgl'])==6 and sum(x['hold_rows'] for x in ct['hgl'])>0 and all(x['triggered'] for x in ct['hgl'] if x['opponent'] in ('HS3','HK2')) and all(ct['rejections'].values())
    assert len(ct['rule_check_rejections'])==7 and all(ct['rule_check_rejections'].values()) and set(ct['rule_check_rejections'])<=set(ct['rejections'])
    src=ROOT/'experiments/2026-12-08_hg-source'
    for n in ('local_checks.json','verify_checks.json'):assert read(src/n)['status']=='passed',n
    for n in ('hg_verify.py','hg_reference.py','g2_verify.py','g2_reference.py','l2_verify.py','l1_verify.py','q1_verify.py','w2_verify.py','w1_verify.py','verify_reference.py','s1_reference.py','l1_reference.py','l2_reference.py'):
        assert sha(HERE/'helpers'/n)==sha(src/'verify'/n),n
    with zipfile.ZipFile(ROOT/build.SOURCES['HGL']['path']) as z:
        assert z.read('hg_reference.py')==(HERE/'helpers/hg_reference.py').read_bytes()==(src/'helpers/hg_reference.py').read_bytes()
        assert z.read('g2_reference.py')==(HERE/'helpers/g2_reference.py').read_bytes()==(src/'helpers/g2_reference.py').read_bytes()
        assert z.read('s1_adapter.py')==(src/'helpers/s1_adapter.py').read_bytes()
    checks.append('check_test.json and the hg-source local/verify checks passed; Host verifiers equal the tested bytes; hg_reference, g2_reference and s1_adapter equal the candidate members')
    save(HERE/'local_checks.json',dict(status='passed',checks=checks,source_manifest_SHA256=sha(HERE/'source_manifest.json'),hg_opponents_SHA256=sha(HERE/'hg_opponents.json'),
         check_test_SHA256=sha(HERE/'check_test.json'),plan_SHA256=sha(HERE/'plan.json')))
    print('HG local checks passed:',len(checks))

if __name__=='__main__':main()
