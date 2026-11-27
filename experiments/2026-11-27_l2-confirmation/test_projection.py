"""Notebookに埋め込む腕の組立て（assemble/project）と相手Q1の提出用ZIP再現を、Hostのファイルで実行して確かめる。Kaggle入力は使わない。"""
import hashlib,json,shutil,tempfile,zipfile
from io import BytesIO
from pathlib import Path
import build
from common import HERE,ROOT,read,save,sha

def main():
 nb=Path(tempfile.mkdtemp())/'nb';job=read(HERE/'plan.json')['jobs'][0];build.notebook(job,nb)
 cells=read(nb/'notebook.ipynb')['cells'];first=cells[0]['source']
 start=first.index('from projection import opponent');end=first.index("state['status']='inputs_checked'",start);code=first[start:end].replace('from projection import opponent\n','')
 fixed=read(HERE/'source_manifest.json');repo=Path(tempfile.mkdtemp());out=Path(tempfile.mkdtemp())
 with zipfile.ZipFile(ROOT/'submissions/learnerr0_v120_20261112_ready.zip') as z:
  (repo/'BaseR0').mkdir()
  for n in z.namelist():(repo/'BaseR0'/n).write_bytes(z.read(n))
 agent={};arms={}
 with zipfile.ZipFile(HERE/'l2_source.zip') as z:
  for n in z.namelist():
   parts=n.split('/')
   if parts[0]=='agent':agent[parts[1]]=z.read(n)
   else:arms.setdefault(parts[1],{})[parts[2]]=z.read(n)
 called=[]
 ns=dict(FIXED=fixed,ACTUAL=fixed['Q1_actual'],REPO=repo,OUT=out,L2AGENT=agent,L2ARMS=arms,shutil=shutil,zipfile=zipfile,hashlib=hashlib,Path=Path,sha=sha,
  save=lambda p,v:Path(p).write_text(json.dumps(v)),opponent=lambda *a:called.append(a[-1]) or 'OpponentAgent',SOURCE=None,EXTENSION=None)
 exec(code,ns)
 for arm in ('Q1','L2'):
  pins=ns['project'](arm);assert {p.name:sha(p) for p in (repo/'SubmissionAgent').iterdir()}==pins==fixed['L2']['candidate']['arms'][arm]['members_sha256']
  # 候補ZIPそのものとも一致
  z=(ROOT/'experiments/2026-11-24_q1-source/Q1_candidate.zip') if arm=='Q1' else (ROOT/'experiments/2026-11-27_l2-source/L2_candidate.zip')
  with zipfile.ZipFile(z) as zz:assert {n:hashlib.sha256(zz.read(n)).hexdigest() for n in zz.namelist()}==pins
 assert ns['select_opponent'](dict(opponent='Q1'))=='OpponentAgent'
 b=json.loads((out/'opponent_Q1_binding.json').read_text());assert b['zip_sha256']=='5a4cd865f78d0647f683228d3a2348d18d0d2899cdb69035c467767728bb00a1'
 assert (repo/'opponent_Q1_submission.zip').read_bytes()==(ROOT/'submissions/learnerr0_q1_v120_20261125_experimental.zip').read_bytes()
 assert {p.name:sha(p) for p in (repo/'OpponentAgent').iterdir()}==fixed['Q1_actual']['members_sha256']
 assert ns['select_opponent'](dict(opponent='B26'))=='OpponentAgent' and called==['B26']
 print('projection test passed: Q1 and L2 match candidate ZIPs; Q1 opponent ZIP is byte-identical to the Q1 submission ZIP')
if __name__=='__main__':main()
