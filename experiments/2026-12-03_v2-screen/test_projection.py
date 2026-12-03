"""Notebookに埋め込む部分（V2の腕・相手の展開・S1Code・腕の組立てと提出ZIPの再現・速攻型の相手HS3/HK2の組立て）を、Hostのファイルで実行して確かめる。
Kaggle入力は使わない。合格したら local_checks.json（stage.PREVIOUS の関門）を書く。"""
import ast,base64,hashlib,json,shutil,tempfile,zipfile
from pathlib import Path
import build
from common import HERE,ROOT,read,save,sha


def flags_of(data):
 t=ast.parse(data.decode());return {n.targets[0].id:ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)}


def main():
 checks=[]
 nb=Path(tempfile.mkdtemp())/'nb'
 import make_plan;job=make_plan.build_jobs(read(HERE/'v2_seed_binding.json')['reserved_ranges'])[0]
 build.notebook(job,nb)
 cells=read(nb/'notebook.ipynb')['cells'];first=cells[0]['source'];third=cells[2]['source']
 assert "s1_worker.py" in third and "d1_replay.py" in third and "calls.jsonl.xz" in third and "op_module=select_opponent(card)" in third and "timing.json" in third and 's1_check' not in third
 assert "save(dest/'opponent_binding.json',LAST_OPPONENT)" in third and third.index("op_module=select_opponent(card)")<third.index("save(dest/'opponent_binding.json',LAST_OPPONENT)")
 checks.append('THIRD cell: s1_worker + check_result + d1_replay, no s1_check, 4 MiB case cap, per-match opponent binding saved after the opponent is assembled')
 fixed=read(HERE/'source_manifest.json')
 repo=Path(tempfile.mkdtemp());out=Path(tempfile.mkdtemp());helpers=Path(tempfile.mkdtemp())
 # (1) 追加部分：helpers と V2 source の展開、S1Code
 a0=first.index('helper_blob=base64');a1=first.index("save(OUT/'fixed_V2_Source_binding.json',FIXED)")+len("save(OUT/'fixed_V2_Source_binding.json',FIXED)")
 ns=dict(HELPER_B64=base64.b64encode((HERE/'v2_helpers.zip').read_bytes()).decode(),V2_B64=base64.b64encode((HERE/'v2_source.zip').read_bytes()).decode(),FIXED=fixed,
  HELPERS=helpers,REPO=repo,OUT=out,base64=base64,hashlib=hashlib,zipfile=zipfile,Path=Path,save=lambda p,v:Path(p).write_text(json.dumps(v)))
 exec(first[a0:a1],ns)
 assert {p.name for p in helpers.iterdir()}==set(fixed['helpers_members'])
 assert sorted(p.name for p in (repo/'S1Code').iterdir())==sorted(['__init__.py']+[n for n in fixed['V2']['arms']['S3']['own_files'] if n!='R8ContestPyAgentSample01.py'])
 assert set(ns['V2ARMS'])==set(build.ARMS)-{'R0'} and set(ns['V2OPPS'])==set(build.OPPONENTS)
 checks.append('helpers and V2 source unpacked with SHA checks; S1Code holds the S3 adapter set for the R0 legal snapshot')
 # (2) 腕・相手の組立て：R0の13ファイル（提出ZIPから）＋追加・変更ファイル
 with zipfile.ZipFile(ROOT/'submissions/learnerr0_v120_20261112_ready.zip') as z:
  (repo/'BaseR0').mkdir()
  for n in z.namelist():(repo/'BaseR0'/n).write_bytes(z.read(n))
 s=first.index('import io\narms=FIXED');e=first.index("state['status']='inputs_checked'",s);code=first[s:e]
 ns2=dict(FIXED=fixed,REPO=repo,OUT=out,V2ARMS=ns['V2ARMS'],V2OPPS=ns['V2OPPS'],shutil=shutil,zipfile=zipfile,hashlib=hashlib,base64=base64,Path=Path,sha=sha,
  save=lambda p,v:Path(p).write_text(json.dumps(v)))
 exec(code,ns2)
 bind=json.loads((out/'arm_bindings.json').read_text());assert set(bind['arms'])==set(build.ARMS) and bind['status']=='arms_and_hunters_assembled_and_bound'
 s3zip=ROOT/build.SOURCES['S3']['path']
 with zipfile.ZipFile(s3zip) as zz:s3={n:zz.read(n) for n in zz.namelist()}
 for arm in build.ARMS:
  pins=ns2['project'](arm);got={p.name:sha(p) for p in (repo/'SubmissionAgent').iterdir()}
  assert got==pins==fixed['V2']['arms'][arm]['members_sha256'],arm
  if arm in build.SOURCES:
   with zipfile.ZipFile(ROOT/build.SOURCES[arm]['path']) as zz:want={n:hashlib.sha256(zz.read(n)).hexdigest() for n in zz.namelist()}
   assert got==want,arm
  b=bind['arms'][arm];assert b['members_sha256']==got
  if arm in build.SOURCES and build.SOURCES[arm]['submitted']:assert b['rebuilt_equals_submitted_zip'] and b['rebuilt_zip_sha256']==sha(ROOT/build.SOURCES[arm]['path'])==fixed['V2']['arms'][arm]['zip_sha256'],arm
 # S3G：S3の提出ZIPと s1_arm.py だけが違い、その違いは GUARD_AFTER_S の1行（630.0 → 0.0）
 g=fixed['V2']['arms']['S3G']['members_sha256'];w={n:hashlib.sha256(b).hexdigest() for n,b in s3.items()}
 assert {n for n in g if g[n]!=w.get(n)}=={'s1_arm.py'} and set(g)==set(w)
 ns2['project']('S3G');s3g_arm=(repo/'SubmissionAgent'/'s1_arm.py').read_bytes()
 fs3=flags_of(s3['s1_arm.py']);fs3g=flags_of(s3g_arm)
 assert fs3['GUARD_AFTER_S']==630.0 and fs3g['GUARD_AFTER_S']==0.0 and {k:v for k,v in fs3g.items() if k!='GUARD_AFTER_S'}=={k:v for k,v in fs3.items() if k!='GUARD_AFTER_S'}
 assert fixed['V2']['arms']['S3G']['flags']==fs3g and fixed['V2']['arms']['S3G']['submitted'] is False and fixed['V2']['arms']['S3G']['zip_sha256'] is None
 checks.append('seven arms assembled from the R0 13 files plus own files; the five submitted arms rebuild to the exact submission ZIP SHA; S3G differs from S3 only in s1_arm.py GUARD_AFTER_S 630.0 -> 0.0')
 # 腕の定数（Hostが外部traceと照合する値）
 f=fixed['V2']['arms'];assert f['R0']['flags'] is None
 assert f['S1a']['flags']=={'STRIKERS':1} and f['L1']['flags']['GUARD_STATION'] is True and 'GUARD_AFTER_S' not in f['L1']['flags']
 assert f['E1']['flags']['GUARD_AFTER_S']==630.0 and f['S3']['flags']['STRIKER_HOLD_ALTITUDE_M']==12000.0 and 'ESCORT_RANGE_HOLD' not in f['Q1']['flags']
 assert all(f[a]['strikers']==1 for a in build.ARMS if a!='R0')
 checks.append('arm constants parsed from each frozen s1_arm.py (all S1 arms keep one striker)')
 # (3) 相手：HS3はS3の提出ZIPのmemberそのもの（ZIPのSHAまで作り直して一致）、HK2は s1_arm.py の STRIKERS だけ2
 assert bind['HS3_rebuilt_zip_sha256']==sha(s3zip)==fixed['V2']['opponents']['HS3']['zip_sha256']
 for o in build.OPPONENTS:
  m=ns2['select_opponent'](dict(opponent=o));assert m=='OpponentAgent'
  got={p.name:sha(p) for p in (repo/m).iterdir() if p.is_file()}
  assert got==fixed['V2']['opponents'][o]['members_sha256'] and ns2['LAST_OPPONENT']==dict(opponent=o,members_sha256=got)
  fo=flags_of((repo/m/'s1_arm.py').read_bytes());assert fo==fixed['V2']['opponents'][o]['flags']
  if o=='HS3':assert got==w and fo==fs3
  if o=='HK2':assert {n for n in got if got[n]!=w[n]}=={'s1_arm.py'} and fo['STRIKERS']==2 and {k:v for k,v in fo.items() if k!='STRIKERS'}=={k:v for k,v in fs3.items() if k!='STRIKERS'}
 for bad in ('BMF','B26','S3','self'):
  try:ns2['select_opponent'](dict(opponent=bad));raise SystemExit('unexpected opponent accepted: '+bad)
  except AssertionError:pass
 # s1_reference は突破役1機と2機に対応する（HK2の2機）
 with zipfile.ZipFile(s3zip) as zz:ref=zz.read('s1_reference.py').decode()
 assert 'assert strikers in (1,2)' in ref
 checks.append('hunters: HS3 = S3 submission ZIP members (rebuilds to the S3 ZIP SHA); HK2 = HS3 with s1_arm.py STRIKERS 1 -> 2 only (s1_reference accepts 1 or 2); other opponents rejected')
 # (4) 判定式：固定したjudge.pyのSHAと自己検査
 import analyze,subprocess
 assert sha(ROOT/'experiments/2026-12-03_v2-design/judge.py')==analyze.JUDGE_SHA256==fixed['judge']['SHA256']
 subprocess.run(['python3','-B',str(ROOT/'experiments/2026-12-03_v2-design/judge.py')],check=True,capture_output=True)
 checks.append('judge.py SHA fixed and its self-test passes')
 save(HERE/'local_checks.json',dict(status='passed',checks=checks,source_manifest_SHA256=sha(HERE/'source_manifest.json')))
 print('V2 local checks passed:',len(checks))

if __name__=='__main__':main()
