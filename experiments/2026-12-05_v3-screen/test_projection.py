"""Notebookに埋め込む部分（V3の腕の展開・腕の組立てと提出ZIPの再現・相手BMRの用意）を、Hostのファイルで実行して確かめる。Kaggle入力は使わない。
腕の定数がKaggle側のprobeの期待値（helpers/s1_probe.py の EXPECTED_FLAGS）と一致すること、判定式・規則検査器の検査の合格も確かめる。
合格したら local_checks.json（stage.PREVIOUS の関門）を書く。"""
import ast,base64,hashlib,json,shutil,tempfile,zipfile
from pathlib import Path
import build
from common import HERE,ROOT,read,save,sha
import verify


def main():
 checks=[]
 nb=Path(tempfile.mkdtemp())/'nb';job=read(HERE/'plan_preview.json')['jobs'][0] if (HERE/'plan_preview.json').exists() else None
 if job is None:
  import make_plan;job=make_plan.build_jobs(read(HERE/'v3_seed_binding.json')['reserved_ranges'])[0]
 build.notebook(job,nb)
 cells=read(nb/'notebook.ipynb')['cells'];first=cells[0]['source'];third=cells[2]['source']
 assert "s1_worker.py" in third and "d1_replay.py" in third and "calls.jsonl.xz" in third and "op_module=select_opponent(card)" in third and "timing.json" in third and 's1_check.py' in third
 assert third.index('s1_check.py')<third.index("timing.json") and '<=4*1024**2' in third
 checks.append('THIRD cell: s1_worker + check_result + d1_replay + s1_check (rule full-row recomputation), 4 MiB case cap')
 fixed=read(HERE/'source_manifest.json');opp=read(HERE/'v3_opponents.json')
 repo=Path(tempfile.mkdtemp());out=Path(tempfile.mkdtemp());helpers=Path(tempfile.mkdtemp())
 # (1) 追加部分：helpers と V3 source の展開（S1Code は空のpackage）
 a0=first.index('helper_blob=base64');a1=first.index("save(OUT/'v3_opponents.json',OPPONENTS_SPEC)")+len("save(OUT/'v3_opponents.json',OPPONENTS_SPEC)")
 ns=dict(HELPER_B64=base64.b64encode((HERE/'v3_helpers.zip').read_bytes()).decode(),V3_B64=base64.b64encode((HERE/'v3_source.zip').read_bytes()).decode(),FIXED=fixed,OPPONENTS_SPEC=opp,
  HELPERS=helpers,REPO=repo,OUT=out,base64=base64,hashlib=hashlib,zipfile=zipfile,Path=Path,save=lambda p,v:Path(p).write_text(json.dumps(v)))
 exec(first[a0:a1],ns)
 assert {p.name for p in helpers.iterdir()}==set(fixed['helpers_members'])
 assert sorted(p.name for p in (repo/'S1Code').iterdir())==['__init__.py']
 assert {'s1_check.py','t1_verify.py','t1_reference.py','g2_verify.py','l2_verify.py','s1_probe.py'}<=set(fixed['helpers_members'])
 checks.append('helpers (with s1_check, t1_verify, g2_verify, l2_verify) and V3 source unpacked with SHA checks; S1Code is an empty package (all four arms carry S1)')
 # (2) 腕の組立て：R0の13ファイル（提出ZIPから）＋各腕の追加・変更ファイル
 with zipfile.ZipFile(ROOT/'submissions/learnerr0_v120_20261112_ready.zip') as z:
  (repo/'BaseR0').mkdir()
  for n in z.namelist():(repo/'BaseR0'/n).write_bytes(z.read(n))
 dist=Path(tempfile.mkdtemp())
 with zipfile.ZipFile(ROOT/'zip_data/simulator_dist_v1.2.0.zip') as z:
  (repo/'Agents/BenchMark').mkdir(parents=True)
  for n in ('__init__.py','args.json','config.json'):(repo/'Agents/BenchMark'/n).write_bytes(z.read('Agents/BenchMark/'+n))
 s=first.index('from projection import opponent');e=first.index("state['status']='inputs_checked'",s);code=first[s:e].replace('from projection import opponent\n','')
 called=[]
 ns2=dict(FIXED=fixed,OPPONENTS_SPEC=opp,REPO=repo,OUT=out,V1ARMS=ns['V1ARMS'],shutil=shutil,zipfile=zipfile,hashlib=hashlib,base64=base64,Path=Path,sha=sha,
  save=lambda p,v:Path(p).write_text(json.dumps(v)),opponent=lambda *a:called.append(a[-1]) or 'Agents/BenchMark',SOURCE=None,EXTENSION=None)
 exec(code,ns2)
 bind=json.loads((out/'arm_bindings.json').read_text());assert set(bind['arms'])==set(build.ARMS)
 for arm in build.ARMS:
  pins=ns2['project'](arm);got={p.name:sha(p) for p in (repo/'SubmissionAgent').iterdir()}
  with zipfile.ZipFile(ROOT/build.SOURCES[arm]['path']) as zz:want={n:hashlib.sha256(zz.read(n)).hexdigest() for n in zz.namelist()}
  assert got==pins==want==fixed['V3']['arms'][arm]['members_sha256'],arm
  b=bind['arms'][arm];assert b['members_sha256']==want
  if build.SOURCES[arm]['submitted']:assert b['rebuilt_equals_submitted_zip'] and b['rebuilt_zip_sha256']==sha(ROOT/build.SOURCES[arm]['path'])==fixed['V3']['arms'][arm]['zip_sha256'],arm
  else:assert fixed['V3']['arms'][arm]['zip_sha256']==sha(ROOT/build.SOURCES[arm]['path']),arm
 assert [a for a in build.ARMS if build.SOURCES[a]['submitted']]==['L2','G2H']
 checks.append('four arms assembled from the R0 13 files plus own files equal their frozen ZIP members; L2 and G2H rebuild to the exact submission ZIP SHA; T1 and L1H equal their candidate ZIP members')
 # 腕の定数：Kaggle側のprobeの期待値（EXPECTED_FLAGS）と、各腕の凍結した s1_arm.py の定数が一致する（probeは一致しなければ試合中に止まる）
 tree=ast.parse((HERE/'helpers/s1_probe.py').read_text());env={}
 for n in tree.body:
  if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('ARM_STRIKERS','ARM_FLAGS','_Q1','_G2H','EXPECTED_FLAGS','CHANGEABLE'):
   exec(compile(ast.Module(body=[n],type_ignores=[]),'s1_probe','exec'),env)
 f=fixed['V3']['arms']
 for arm in build.ARMS:
  assert {k:f[arm]['flags'].get(k) for k in env['ARM_FLAGS']}==env['EXPECTED_FLAGS'][arm],arm
  assert f[arm]['strikers']==env['ARM_STRIKERS'][arm]==1 and set(f[arm]['flags'])-set(env['ARM_FLAGS'])=={'STRIKERS'},arm
 assert f['T1']['flags']==dict(f['G2H']['flags'],STRIKER_THREAT_DESCENT=True) and f['L2']['flags']['GUARD_AFTER_S']==630.0 and f['L1H']['flags']['STRIKER_HOLD_ALTITUDE_M'] is None
 assert env['CHANGEABLE']=={'L2':('turn','target'),'G2H':('turn','target','pitch'),'T1':('turn','target','pitch'),'L1H':('turn','target','pitch')}
 checks.append('arm constants parsed from each frozen s1_arm.py equal the probe expectations; T1 = G2H + STRIKER_THREAT_DESCENT')
 # (3) 相手：BMFは配布のまま、BMR・BMAは設定ファイルだけ置き換え
 with zipfile.ZipFile(ROOT/'zip_data/simulator_dist_v1.2.0.zip') as z:cfg=json.loads(z.read('Agents/BenchMark/config.json'))
 v1=read(ROOT/'experiments/2026-12-03_v1-screen/v1_opponents.json')
 assert opp['overrides']=={'BMR':v1['overrides']['BMR']} and opp['members_sha256']=={'BMR':v1['members_sha256']['BMR']} and opp['base_members_sha256']==v1['base_members_sha256']
 m=ns2['select_opponent'](dict(opponent='BMR'));folder=repo/m
 assert m=='OpponentAgent' and {p.name:sha(p) for p in folder.iterdir() if p.is_file()}==opp['members_sha256']['BMR']
 conf=json.loads((folder/'config.json').read_text());kind=json.loads((folder/'args.json').read_text())['type'];got=conf[kind]
 assert kind=='Random' and got==cfg['Random']==verify.expected_opponent_config('BMR')
 assert called==['BenchMark']
 for bad in ('BMF','BMA','B26'):
  try:ns2['select_opponent'](dict(opponent=bad));raise SystemExit('unexpected opponent accepted')
  except AssertionError:pass
 checks.append('opponent: BMR = distributed BenchMark with args type Random (the same bytes as V1); BMF, BMA, B26 rejected')
 # (4) 判定式：固定したjudge.pyのSHAと自己検査（test_judge.py）
 import analyze,subprocess
 assert sha(ROOT/'experiments/2026-12-05_v3-design/judge.py')==analyze.JUDGE_SHA256==fixed['judge']['SHA256']
 subprocess.run(['python3','-B','test_judge.py'],cwd=ROOT/'experiments/2026-12-05_v3-design',check=True,capture_output=True)
 checks.append('judge.py SHA fixed and test_judge.py passes')
 # (5) 規則検査器と候補の手元検査：s1_check の検査（check_test.json）・T1 source・G2 source の検査が合格し、helpers の検査器は検査したbytesと同じ
 assert read(HERE/'check_test.json')['status']=='passed' and read(HERE/'check_test.json')['rule_checks_all_four_arms'] is True
 t1s=ROOT/'experiments/2026-12-05_t1-source';g2s=ROOT/'experiments/2026-12-03_g2-source'
 assert read(t1s/'local_checks.json')['status']=='passed' and read(t1s/'verify_checks.json')['status']=='passed' and read(g2s/'local_checks.json')['status']=='passed'
 for n in ('t1_verify.py','t1_reference.py','g2_verify.py','s3_verify.py','l2_verify.py','l1_verify.py','verify_reference.py','w1_verify.py','s1_reference.py'):
  assert sha(HERE/'helpers'/n)==sha(t1s/'verify'/n),n
 with zipfile.ZipFile(ROOT/build.SOURCES['T1']['path']) as z:assert z.read('t1_reference.py')==(HERE/'helpers/t1_reference.py').read_bytes()
 checks.append('check_test.json, T1 source local/verify checks and G2 source local checks passed; Host verifiers equal the tested bytes; t1_reference equals the candidate member')
 save(HERE/'local_checks.json',dict(status='passed',checks=checks,source_manifest_SHA256=sha(HERE/'source_manifest.json'),v3_opponents_SHA256=sha(HERE/'v3_opponents.json'),check_test_SHA256=sha(HERE/'check_test.json')))
 print('V3 local checks passed:',len(checks))

if __name__=='__main__':main()
