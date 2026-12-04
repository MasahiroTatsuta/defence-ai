"""Notebookに埋め込む提出用ZIPの再現・展開（project）と相手の選択（select_opponent）を、Hostのファイルで実行して確かめる。Kaggle入力は使わない
（S3実ZIP7の test_projection.py と同じ検査を、G2の凍結〈g2_source.zip〉の組み方に合わせたもの）。加えて、全7カードのNotebookを生成し、各セルが Python 3.10 として構文解析できることを確かめる。"""
import ast,hashlib,json,shutil,tempfile,zipfile
from pathlib import Path
import build
from common import HERE,ROOT,read,save,sha

def main():
 plan=read(HERE/'plan.json');actual=read(HERE/'actual_zip.json')
 for job in plan['jobs']:
  nb=Path(tempfile.mkdtemp())/'nb';build.notebook(job,nb)
  for c in read(nb/'notebook.ipynb')['cells']:ast.parse(c['source'],feature_version=(3,10))
 job=plan['jobs'][0];nb=Path(tempfile.mkdtemp())/'nb';build.notebook(job,nb)
 cells=read(nb/'notebook.ipynb')['cells'];first=cells[0]['source'];third=cells[2]['source']
 assert 'G2HBuild' in first and 'actual_ZIP_binding.json' in first and "card['opponent']=='self'" in first and 'arm_bindings.json' not in first
 assert 's1_worker.py' in third and 'd1_replay.py' in third and 's1_check.py' in third and 'op_module=select_opponent(card)' in third
 start=first.index('from projection import opponent');end=first.index("state['status']='inputs_checked'",start);code=first[start:end].replace('from projection import opponent\n','')
 fixed=read(HERE/'source_manifest.json');repo=Path(tempfile.mkdtemp());out=Path(tempfile.mkdtemp())
 with zipfile.ZipFile(ROOT/'submissions/learnerr0_v120_20261112_ready.zip') as z:
  (repo/'BaseR0').mkdir()
  for n in z.namelist():(repo/'BaseR0'/n).write_bytes(z.read(n))
 g2arms={};g2opps={}
 with zipfile.ZipFile(HERE/'g2_source.zip') as z:
  for n in z.namelist():
   parts=n.split('/');(g2arms if parts[0]=='arms' else g2opps).setdefault(parts[1],{})[parts[2]]=z.read(n)
 called=[]
 def run(job_):
  ns=dict(FIXED=fixed,ACTUAL=actual,JOB=job_,REPO=repo,OUT=out,G2ARMS=g2arms,G2OPPS=g2opps,shutil=shutil,zipfile=zipfile,hashlib=hashlib,Path=Path,sha=sha,
   save=lambda p,v:Path(p).write_text(json.dumps(v)),opponent=lambda *a:called.append(a[-1]) or 'OpponentAgent',SOURCE=None,EXTENSION=None)
  exec(code,ns);return ns
 ns=run(job)
 pins=ns['project']('G2H');assert {p.name:sha(p) for p in (repo/'SubmissionAgent').iterdir()}==pins==actual['members_sha256']
 # 探索・追試で使った候補ZIP（G2H_candidate.zip）とも全member一致
 with zipfile.ZipFile(ROOT/'experiments/2026-12-03_g2-source/G2H_candidate.zip') as zz:assert {n:hashlib.sha256(zz.read(n)).hexdigest() for n in zz.namelist()}==pins
 assert (repo/'actual_submission.zip').read_bytes()==(HERE/actual['name']).read_bytes()
 b=json.loads((out/'actual_ZIP_binding.json').read_text());assert b==dict(status='SubmissionAgent_extracted_from_actual_ZIP_bytes',zip_sha256=actual['zip_sha256'],bytes=actual['bytes'],members_sha256=actual['members_sha256'],zip_copied_to_output=False)
 for bad in ('S3G','R0','L1H'):
  try:ns['project'](bad)
  except (AssertionError,KeyError):pass
  else:raise SystemExit('project accepted '+bad)
 # 実ZIP以外の段階では使わない
 try:run(dict(job,phase='exploration'))['project']('G2H')
 except AssertionError:pass
 else:raise SystemExit('project accepted a non actual_ZIP phase')
 assert ns['select_opponent'](dict(opponent='self'))=='OpponentAgent' and {p.name:sha(p) for p in (repo/'OpponentAgent').iterdir()}==actual['members_sha256']
 for o in ('H4','BenchMark','C0'):assert ns['select_opponent'](dict(opponent=o))=='OpponentAgent'
 assert called==['H4','BenchMark','C0']
 for o in ('S3G','B26','HS3'):
  try:ns['select_opponent'](dict(opponent=o))
  except AssertionError:pass
  else:raise SystemExit('unexpected opponent accepted '+o)
 # ZIPの改変は拒否
 ns2=run(job);ns2['ACTUAL']=dict(actual,zip_sha256='0'*64)
 try:ns2['project']('G2H')
 except AssertionError:pass
 else:raise SystemExit('wrong ZIP SHA accepted')
 save(HERE/'local_checks.json',dict(status='passed',checks=['7 cards: notebooks parse (Python 3.10)','Kaggle-side ZIP rebuild is byte-identical to '+actual['name'],'members equal G2H_candidate.zip used in exploration/confirmation',
  'only the extraction of the rebuilt ZIP is used; self opponent copies it','wrong arms, wrong phase, unexpected opponents and a wrong ZIP SHA are rejected'],source_manifest_SHA256=sha(HERE/'source_manifest.json'),actual_zip_SHA256=actual['zip_sha256']))
 print('projection test passed: Kaggle-side ZIP rebuild is byte-identical to',actual['name'],'and only its extraction is used; self opponent copies it; 2 notebooks parse')
if __name__=='__main__':main()
