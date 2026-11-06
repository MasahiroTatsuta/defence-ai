"""固定13memberの実ZIP/参照重みを/tmpへ展開。重みをOutputへ複製しない。"""
import shutil
from pathlib import Path
from artifacts import find_inputs,sha

def opponent(root,repo,source,extension,name):
 spec=source['spec'];pin=spec['bindings']['opponents'][name];target=Path(repo)/'OpponentAgent'
 if target.exists():shutil.rmtree(target)
 if name in ('H4','BenchMark'):
  module='H4' if name=='H4' else 'Agents/BenchMark';folder=Path(repo)/module
 elif name=='C0':
  from c0_reference import install
  install(root,target,extension['c0_reference']);module='OpponentAgent';folder=target
 else:
  target.mkdir();module='OpponentAgent';folder=target
  for n,h in pin['members_sha256'].items():
   if n=='model.pth':
    filename='Learner-'+('25' if name=='A25' else '26')+'.pth';found=sorted(p for p in find_inputs(root,filename) if sha(p)==h);assert found,'fixed opponent weight missing'
    shutil.copy2(found[0],target/n)
   elif n=='checkpoint.json':
    if name=='B26':shutil.copy2(Path(repo)/'opponent_checkpoint.json',target/n)
    else:(target/n).write_text(extension['A25_checkpoint'])
   else:shutil.copy2(Path(repo)/'SubmissionAgent'/n,target/n)
 for n,h in pin['members_sha256'].items():assert sha(folder/n)==h,(name,n)
 return module
