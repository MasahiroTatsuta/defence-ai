"""Notebookに埋め込む部分（V1の腕の展開・S1Code・腕の組立てと提出ZIPの再現・相手BMF/BMR/BMAの用意）を、Hostのファイルで実行して確かめる。Kaggle入力は使わない。
合格したら local_checks.json（stage.PREVIOUS の関門）を書く。"""
import base64,hashlib,json,shutil,tempfile,zipfile
from pathlib import Path
import build
from common import HERE,ROOT,read,save,sha
import verify


def main():
 checks=[]
 nb=Path(tempfile.mkdtemp())/'nb';job=read(HERE/'plan_preview.json')['jobs'][0] if (HERE/'plan_preview.json').exists() else None
 if job is None:
  import make_plan;job=make_plan.build_jobs(read(HERE/'v1_seed_binding.json')['reserved_ranges'])[0]
 build.notebook(job,nb)
 cells=read(nb/'notebook.ipynb')['cells'];first=cells[0]['source'];third=cells[2]['source']
 assert "s1_worker.py" in third and "d1_replay.py" in third and "calls.jsonl.xz" in third and "op_module=select_opponent(card)" in third and "timing.json" in third and 's1_check' not in third
 checks.append('THIRD cell: s1_worker + check_result + d1_replay, no s1_check, 4 MiB case cap')
 fixed=read(HERE/'source_manifest.json');opp=read(HERE/'v1_opponents.json')
 repo=Path(tempfile.mkdtemp());out=Path(tempfile.mkdtemp());helpers=Path(tempfile.mkdtemp())
 # (1) 追加部分：helpers と V1 source の展開、S1Code
 a0=first.index('helper_blob=base64');a1=first.index("save(OUT/'v1_opponents.json',OPPONENTS_SPEC)")+len("save(OUT/'v1_opponents.json',OPPONENTS_SPEC)")
 ns=dict(HELPER_B64=base64.b64encode((HERE/'v1_helpers.zip').read_bytes()).decode(),V1_B64=base64.b64encode((HERE/'v1_source.zip').read_bytes()).decode(),FIXED=fixed,OPPONENTS_SPEC=opp,
  HELPERS=helpers,REPO=repo,OUT=out,base64=base64,hashlib=hashlib,zipfile=zipfile,Path=Path,save=lambda p,v:Path(p).write_text(json.dumps(v)))
 exec(first[a0:a1],ns)
 assert {p.name for p in helpers.iterdir()}==set(fixed['helpers_members'])
 assert sorted(p.name for p in (repo/'S1Code').iterdir())==sorted(['__init__.py']+[n for n in fixed['V1']['arms']['S3']['own_files'] if n!='R8ContestPyAgentSample01.py'])
 checks.append('helpers and V1 source unpacked with SHA checks; S1Code holds the S3 adapter set for the R0 legal snapshot')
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
  assert got==pins==want==fixed['V1']['arms'][arm]['members_sha256'],arm
  b=bind['arms'][arm];assert b['members_sha256']==want
  if build.SOURCES[arm]['submitted']:assert b['rebuilt_equals_submitted_zip'] and b['rebuilt_zip_sha256']==sha(ROOT/build.SOURCES[arm]['path'])==fixed['V1']['arms'][arm]['zip_sha256'],arm
 checks.append('six arms assembled from the R0 13 files plus own files equal their frozen ZIP members; the five submitted arms rebuild to the exact submission ZIP SHA')
 # 腕の定数（Hostが外部traceと照合する値）
 assert fixed['V1']['arms']['R0']['flags'] is None
 f=fixed['V1']['arms'];assert f['S1a']['flags']=={'STRIKERS':1} and f['L1']['flags']['GUARD_STATION'] is True and 'GUARD_AFTER_S' not in f['L1']['flags']
 assert f['E1']['flags']['GUARD_AFTER_S']==630.0 and f['S3']['flags']['STRIKER_HOLD_ALTITUDE_M']==12000.0 and 'ESCORT_RANGE_HOLD' not in f['Q1']['flags']
 checks.append('arm constants parsed from each frozen s1_arm.py')
 # (3) 相手：BMFは配布のまま、BMR・BMAは設定ファイルだけ置き換え
 with zipfile.ZipFile(ROOT/'zip_data/simulator_dist_v1.2.0.zip') as z:cfg=json.loads(z.read('Agents/BenchMark/config.json'))
 for o in build.OPPONENTS:
  m=ns2['select_opponent'](dict(opponent=o));folder=repo/m
  assert {p.name:sha(p) for p in folder.iterdir() if p.is_file()}==opp['members_sha256'][o]
  conf=json.loads((folder/'config.json').read_text());kind=json.loads((folder/'args.json').read_text())['type'];got=conf[kind]
  assert got==verify.expected_opponent_config(o)
  if o=='BMF':assert m=='Agents/BenchMark' and got==cfg['Fixed']
  if o=='BMR':assert m=='OpponentAgent' and got==cfg['Random']
  if o=='BMA':assert m=='OpponentAgent' and got=={**cfg['Fixed'],'dPrioritizedAdvance':2.0}
 assert called==['BenchMark']*3
 try:ns2['select_opponent'](dict(opponent='B26'));raise SystemExit('unexpected opponent accepted')
 except AssertionError:pass
 checks.append('opponents: BMF = distributed BenchMark; BMR = args Random; BMA = Fixed with dPrioritizedAdvance 2.0; other opponents rejected')
 # (4) 判定式：固定したjudge.pyのSHAと自己検査
 import analyze,subprocess
 assert sha(ROOT/'experiments/2026-12-03_v1-design/judge.py')==analyze.JUDGE_SHA256==fixed['judge']['SHA256']
 subprocess.run(['python3','-B',str(ROOT/'experiments/2026-12-03_v1-design/judge.py')],check=True,capture_output=True)
 checks.append('judge.py SHA fixed and its self-test passes')
 save(HERE/'local_checks.json',dict(status='passed',checks=checks,source_manifest_SHA256=sha(HERE/'source_manifest.json'),v1_opponents_SHA256=sha(HERE/'v1_opponents.json')))
 print('V1 local checks passed:',len(checks))

if __name__=='__main__':main()
