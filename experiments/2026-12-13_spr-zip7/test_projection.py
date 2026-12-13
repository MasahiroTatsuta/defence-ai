"""Notebookに埋め込む提出用ZIPの再現・展開（project）と相手の選択（select_opponent）を、Hostのファイルで実行して確かめる。Kaggle入力は使わない。
加えて、全カードのNotebookを生成し、各セルが Python 3.10 として構文解析できることを確かめる（LC実ZIP7の test_projection.py と同じ型）。結果は local_checks.json。"""
import ast,hashlib,json,shutil,tempfile,zipfile
from pathlib import Path
import build
from common import HERE,ROOT,read,save,sha
from stage import PREVIOUS

def main():
 plan=read(HERE/'plan.json');actual=read(HERE/'actual_zip.json');fixed=read(HERE/'source_manifest.json')
 assert plan['previous_gate']['path']==PREVIOUS['path'] and plan['previous_gate']['SHA256']==sha(ROOT/PREVIOUS['path']) and plan['previous_gate']['value'] in PREVIOUS['allowed']
 for job in plan['jobs']:
  nb=Path(tempfile.mkdtemp())/'nb';build.notebook(job,nb)
  for c in read(nb/'notebook.ipynb')['cells']:ast.parse(c['source'],feature_version=(3,10))
 job=plan['jobs'][0];nb=Path(tempfile.mkdtemp())/'nb';build.notebook(job,nb)
 cells=read(nb/'notebook.ipynb')['cells'];first=cells[0]['source'];third=cells[2]['source']
 assert 'SPRBuild' in first and 'actual_ZIP_binding.json' in first and "o=='self'" in first and 'select_opponent(card)' in third and 'opponent_binding.json' in third
 start=first.index('from projection import opponent');end=first.index("state['status']='inputs_checked'",start);code=first[start:end].replace('from projection import opponent\n','')
 repo=Path(tempfile.mkdtemp());out=Path(tempfile.mkdtemp())
 with zipfile.ZipFile(ROOT/'submissions/learnerr0_v120_20261112_ready.zip') as z:
  (repo/'BaseR0').mkdir()
  for n in z.namelist():(repo/'BaseR0'/n).write_bytes(z.read(n))
 lcarms={}
 with zipfile.ZipFile(HERE/'spr_source.zip') as z:
  for n in z.namelist():
   parts=n.split('/')
   if parts[0]=='arms':lcarms.setdefault(parts[1],{})[parts[2]]=z.read(n)
 called=[]
 def run(job_,actual_=actual):
  ns=dict(FIXED=fixed,ACTUAL=actual_,JOB=job_,REPO=repo,OUT=out,LCARMS=lcarms,LCOPPS={},shutil=shutil,zipfile=zipfile,hashlib=hashlib,Path=Path,sha=sha,
   save=lambda p,v:Path(p).write_text(json.dumps(v)),opponent=lambda *a:called.append(a[-1]) or 'Agents/'+a[-1],SOURCE=None,EXTENSION=None)
  exec(code,ns);return ns
 ns=run(job)
 b=json.loads((out/'arm_bindings.json').read_text());assert b['arms']['LC']['rebuilt_equals_submitted_zip'] is True and b['arms']['LC']['zip_sha256']==read(ROOT/'experiments/2026-12-10_lc-zip7/actual_zip.json')['zip_sha256']
 pins=ns['project']('SPR');assert {p.name:sha(p) for p in (repo/'SubmissionAgent').iterdir()}==pins==actual['members_sha256']
 # 試験で使った候補ZIP（SPR_candidate.zip）とも全member一致
 with zipfile.ZipFile(ROOT/'experiments/2026-12-13_spr-source/SPR_candidate.zip') as zz:assert {n:hashlib.sha256(zz.read(n)).hexdigest() for n in zz.namelist()}==pins
 assert (repo/'actual_submission.zip').read_bytes()==(HERE/actual['name']).read_bytes()
 bd=json.loads((out/'actual_ZIP_binding.json').read_text());assert bd==dict(status='SubmissionAgent_extracted_from_actual_ZIP_bytes',zip_sha256=actual['zip_sha256'],bytes=actual['bytes'],members_sha256=actual['members_sha256'],zip_copied_to_output=False)
 rejected=[]
 for bad in ('LC','R0','L2','LCD'):
  try:ns['project'](bad)
  except (AssertionError,KeyError):rejected.append('arm '+bad)
  else:raise SystemExit('project accepted '+bad)
 try:run(dict(job,phase='confirmation'))['project']('SPR')
 except AssertionError:rejected.append('non actual_ZIP phase')
 else:raise SystemExit('project accepted a non actual_ZIP phase')
 assert ns['select_opponent'](dict(opponent='self'))=='OpponentAgent' and {p.name:sha(p) for p in (repo/'OpponentAgent').iterdir()}==actual['members_sha256']
 assert ns['LAST_OPPONENT']==dict(opponent='self',members_sha256=actual['members_sha256'])
 for o in ('H4','BenchMark','C0'):assert ns['select_opponent'](dict(opponent=o))=='Agents/'+o and ns['LAST_OPPONENT']==dict(opponent=o,module='Agents/'+o)
 assert called==['H4','BenchMark','C0']
 for o in ('Q1','B26','HS3','BMR','LC'):
  try:ns['select_opponent'](dict(opponent=o))
  except AssertionError:rejected.append('opponent '+o)
  else:raise SystemExit('unexpected opponent accepted '+o)
 ns2=run(job,dict(actual,zip_sha256='0'*64))
 try:ns2['project']('SPR')
 except AssertionError:rejected.append('wrong ZIP SHA')
 else:raise SystemExit('wrong ZIP SHA accepted')
 save(HERE/'local_checks.json',dict(status='passed',checks=['notebooks parse (2 jobs)','arm bindings rebuild the LC submission ZIP','Kaggle-side SPR ZIP rebuild is byte-identical to the actual ZIP and only its extraction is used',
   'members equal SPR_candidate.zip','self opponent copies the extracted actual ZIP','H4/BenchMark/C0 via projection'],rejected=rejected,
   source_manifest_SHA256=sha(HERE/'source_manifest.json'),plan_SHA256=sha(HERE/'plan.json'),actual_zip_SHA256=actual['zip_sha256'],build_SHA256=sha(HERE/'build.py'),posts=0))
 print('projection test passed;',len(rejected),'rejections:',rejected)
if __name__=='__main__':main()
