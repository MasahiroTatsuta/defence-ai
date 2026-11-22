"""Notebookに埋め込む腕の組立て（assemble/project）と相手W1の提出用ZIP再現を、Hostのファイルで実行して確かめる。Kaggle入力は使わない。"""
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
 with zipfile.ZipFile(HERE/'d2_source.zip') as z:
  for n in z.namelist():
   parts=n.split('/')
   if parts[0]=='agent':agent[parts[1]]=z.read(n)
   else:arms.setdefault(parts[1],{})[parts[2]]=z.read(n)
 called=[]
 ns=dict(FIXED=fixed,ACTUAL=fixed['W1_actual'],REPO=repo,OUT=out,D2AGENT=agent,D2ARMS=arms,shutil=shutil,zipfile=zipfile,hashlib=hashlib,Path=Path,sha=sha,
  save=lambda p,v:Path(p).write_text(json.dumps(v)),opponent=lambda *a:called.append(a[-1]) or 'OpponentAgent',SOURCE=None,EXTENSION=None)
 exec(code,ns)
 for arm in ('W1','D2'):
  pins=ns['project'](arm);assert {p.name:sha(p) for p in (repo/'SubmissionAgent').iterdir()}==pins==fixed['D2']['candidate']['arms'][arm]['members_sha256']
  # 候補ZIPそのものとも一致
  z=(ROOT/'experiments/2026-11-20_w1-source/W1_candidate.zip') if arm=='W1' else (ROOT/'experiments/2026-11-21_d2-source/D2_candidate.zip')
  with zipfile.ZipFile(z) as zz:assert {n:hashlib.sha256(zz.read(n)).hexdigest() for n in zz.namelist()}==pins
 assert ns['select_opponent'](dict(opponent='W1'))=='OpponentAgent'
 b=json.loads((out/'opponent_W1_binding.json').read_text());assert b['zip_sha256']=='54d7eebd43f46bf05f3740a616348d7e3cfeb53208b6764d10f43063d1716679'
 assert (repo/'opponent_W1_submission.zip').read_bytes()==(ROOT/'submissions/learnerr0_w1_v120_20261121_experimental.zip').read_bytes()
 assert {p.name:sha(p) for p in (repo/'OpponentAgent').iterdir()}==fixed['W1_actual']['members_sha256']
 assert ns['select_opponent'](dict(opponent='B26'))=='OpponentAgent' and called==['B26']
 print('projection test passed: W1 and D2 match candidate ZIPs; W1 opponent ZIP is byte-identical to the W1 submission ZIP')
if __name__=='__main__':main()
