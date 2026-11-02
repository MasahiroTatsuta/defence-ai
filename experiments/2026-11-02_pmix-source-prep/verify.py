"""標準Pythonとスタブで候補Sourceの経路・改変・拒否を確認する。"""
import ast,copy,hashlib,json,sys,types
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]; C=HERE/'candidate'
sys.path.insert(0,str(HERE));from pmix_route import opponent,select_binding,C0_MODEL_SHA,B26_MODEL_SHA
manifest=json.loads((HERE/'candidate_manifest.json').read_text());files={str(p.relative_to(C)):hashlib.sha256(p.read_bytes()).hexdigest() for p in C.rglob('*') if p.is_file() and '__pycache__' not in p.parts};assert files==manifest['candidate_files']
for p in C.rglob('*.py'):ast.parse(p.read_text(),feature_version=(3,10))
assert Counter(opponent('Pmix',i) for i in range(8))=={'H4':2,'C0':2,'B26':4}
assert Counter(opponent('Ctrain',i) for i in range(8))=={'H4':4,'C0':4}
for arm in ('Ctrain','Pmix'):
 for mode in ('smoke','main'):
  cfg=json.loads((C/mode/arm/'config.json').read_text()); assert cfg['pool']['arm']==arm and cfg['match_maker_args']['pool']['arm']==arm
  assert cfg['pool']['seed']==(27810000 if mode=='smoke' else 27812000)
for mode in ('smoke','main'):
 a=json.loads((C/mode/'Ctrain/config.json').read_text());b=json.loads((C/mode/'Pmix/config.json').read_text())
 for v in (a,b):v.pop('save_dir');v['pool'].pop('arm');v['match_maker_args']['pool'].pop('arm',None)
 assert a==b
base={'package':'C0','members':{'model.pth':C0_MODEL_SHA}};b26={'model.pth':B26_MODEL_SHA}
for i in range(8):
 env=types.SimpleNamespace(pool_info={'arm':'Pmix','index':i,'opponent_kind':opponent('Pmix',i)})
 assert select_binding(env,base,b26)['package']==('B26' if i>=4 else 'C0')
 env.pool_info['opponent_kind']='A25'
 try:select_binding(env,base,b26);raise AssertionError('invalid route accepted')
 except ValueError:pass
# 実候補のsetAgent ASTを実行し、元のsetAgent呼出し後の経路と陣営を照合。
tree=ast.parse((C/'helpers/pool_models.py').read_text());cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='PoolMatchMaker');fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='setAgent')
class Base:
 def setAgent(self,ret,matchType,worker_index):
  self.called+=1;return {'Blue':{'Policy':'Learner','Weight':-1},'Red':{'Policy':'Initial','Weight':-1}}
node=ast.ClassDef(name='Probe',bases=[ast.Name(id='Base',ctx=ast.Load())],keywords=[],body=[fn],decorator_list=[]);module=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]));ns={'Base':Base,'copy':copy};exec(compile(module,'candidate-setAgent','exec'),ns)
for arm in ('Ctrain','Pmix'):
 for i in range(8):
  obj=ns['Probe']();obj.config={'pool':{'arm':arm,'mode':'main'}};obj.pool_index=i;obj.teams=('Blue','Red');obj.called=0
  result=obj.setAgent({},'train',0);kind=opponent(arm,i);expected='H4' if kind=='H4' else 'FrozenL50'; learner='Blue' if i%2==0 else 'Red';enemy='Red' if i%2==0 else 'Blue'
  assert obj.called==1 and result[learner]['Policy']=='Learner' and result[enemy]['Policy']==expected and obj.pool_opponent_kind==kind
try:exec((C/'run_native.py').read_text(),{});raise AssertionError('launcher did not refuse')
except RuntimeError as e:assert 'PREPARATION ONLY' in str(e)
print('PASS: archive integrity, Python3.10, config parity, schedule, B26 binding, rejection, real setAgent, launch guard')
