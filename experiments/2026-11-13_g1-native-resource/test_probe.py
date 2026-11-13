"""実Source deployと外部loggerの透明性をstdlib境界stubで確認。nativeは起動しない。"""
import ast,copy,hashlib,importlib,itertools,json,math,sys,tempfile,types,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
PARENT=ROOT/'experiments/2026-11-13_g1-source'
codec=types.ModuleType('codec');codec.rng=lambda:{};codec.encoded=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode();codec.digest=lambda x:hashlib.sha256(codec.encoded(x)).hexdigest();sys.modules['codec']=codec
sys.path.insert(0,str(HERE/'helpers'))
from g1_probe import Probe
from g1_check import verify
from stage_io import Stream
fixture=ast.parse((PARENT/'test_agent.py').read_text());needed={'RuntimeTable','Vec','Obs','Motion','Origin','obs','agent'}
ns=dict(math=math,types=types);exec(compile(ast.Module(body=[n for n in fixture.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in needed],type_ignores=[]),'<Source655-stdlib-boundary>','exec'),ns)
Vec=ns['Vec'];ns['Motion'].getAZ=lambda self:self.yaw;ns['Origin'].getAZ=lambda self:self.motion.yaw

def package(name):
 module=types.ModuleType(name);module.__path__=[str(PARENT/'helpers')];sys.modules[name]=module
 return importlib.import_module(name+'.g1_adapter')
package('G1Code')

def deploy_module(source,g1,pkg_name,path):
 module=types.ModuleType(pkg_name+'.R8ContestPyAgentSample01');module.__file__=str(path);module.__package__=pkg_name
 module.__dict__.update(dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:Vec([0]*shape[0]),array=lambda v:Vec(v),float32=float,inf=float('inf'),linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),atan2=math.atan2,cos=math.cos,sin=math.sin,calcRNorm=lambda *args:.1,Track3D=lambda:types.SimpleNamespace(to_json=lambda:{})))
 if g1:module._g1_apply_turn=package(pkg_name).apply_turn
 tree=ast.parse(source);fn=next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
 exec(compile(ast.Module(body=[fn],type_ignores=[]),str(path),'exec'),module.__dict__);module.R8ContestPyAgentSample01=type('Agent',(),{'deploy':module.deploy})
 return module

def pack(v):
 if isinstance(v,dict):return {'@':'dict','items':[[k,pack(x)] for k,x in v.items()]}
 if isinstance(v,list):return {'@':'list','items':[pack(x) for x in v]}
 return v

def summary(a,own):
 i=a.actionInfos[own];return dict(dst=list(i.dstDir),last=a.last_action_obs[own],launch=i.launchFlag,history=i.lastShotTimes,decision=a.observables[own])

def main():
 base=zipfile.ZipFile(ROOT/'submissions/learnerr0_v120_20261112_ready.zip').read('R8ContestPyAgentSample01.py').decode()
 patched=zipfile.ZipFile(PARENT/'G1_candidate.zip').read('R8ContestPyAgentSample01.py').decode();comparisons=0;checks=[]
 with tempfile.TemporaryDirectory(prefix='g1_probe_',dir=HERE) as tmp:
  for index,(g1,mode,mws,turn) in enumerate(itertools.product((False,True),('normal','measured'),(False,True),(0,5,10))):
   dest=Path(tmp)/str(index);dest.mkdir();card=dict(card_id=str(index),mode=mode,variant='G1' if g1 else 'R0',opponent='B26');save(dest/'card.json',card)
   source=patched if g1 else base;source_path=dest/'Agent.py';source_path.write_text(source)
   reference=deploy_module(source,g1,'Reference'+str(index),source_path);observed=deploy_module(source,g1,'Observed'+str(index),source_path);probe=Probe(dest,mode);probe.install(observed)
   calls=Stream(dest/'calls.jsonl.xz',1024**2)
   for own in ('F1','F2','F3','F4'):
    outcomes=[];action=dict(turn=turn,pitch=4,target=0,shotInterval=0,shotThreshold=2)
    for module in (reference,observed):
     a,name,raw=ns['agent'](own);a.getFullName=lambda name=name:'Red/'+name+':Agent';a.getTeam=lambda:'Red'
     if mws and own=='F1':a.mws[0]=[types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))]
     incoming=[dict(action)];module.R8ContestPyAgentSample01.deploy(a,incoming);assert incoming==[action];outcomes.append(summary(a,name))
    assert outcomes[0]==outcomes[1],(index,own)
    calls.write(dict(kind='step',agent='Red/'+own+':Agent',action=pack([action])))
    comparisons+=1
   calls.write(dict(kind='step',agent='untraced_rule_None',action=None))
   calls.write(dict(kind='step',agent='untraced_rule_dict',action=pack(dict(turn=5))))
   calls.close();probe.close(dest);checks.append(verify(dest))
 assert comparisons==96 and all(c['status']=='passed' for c in checks)
 save(HERE/'local_checks.json',dict(status='passed',actual_deploy_wrapper_comparisons=96,normal_measured_MWS_turn_variants=24,untraced_rule_None_and_dict_regression=True,independent_reference_checks=24,
  original_deploy_body_retained=True,snapshot_and_apply_once=True,nonturn_and_input_action_unchanged=True,
  per_team_single_guard=True,body_basis_and_last_action_checked=True,native_ML_or_numpy_imported=False,
  NN_RNG_boundary_stub=True,real_RNG_and_NN_replay_required_on_Kaggle=True,
  helper_SHA256={p.name:sha(p) for p in (HERE/'helpers').glob('*.py')}))
 print(dict(status='passed',comparisons=96,independent_checks=len(checks)))

if __name__=='__main__':main()
