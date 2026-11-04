"""人工原票で別UUIDの対応比較と欠損拒否を検査。native成功を主張しない。"""
import hashlib,json,sys,tempfile
from pathlib import Path
import staged_episodes_impl as audit
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'2026-11-02_pmix-source-prep'))
from pmix_route import opponent,C0_MODEL_SHA,B26_MODEL_SHA
audit.validated_utilities=lambda probe:{}
audit.digest=lambda probe:'d'*64
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v))
with tempfile.TemporaryDirectory() as d:
 roots={};arms=[('Ctrain','Ctrain',0,27810000),('Pmix','Pmix',0,27810000),('Pmix-route0','Pmix',0,27810004),('Pmix-route4','Pmix',4,27810004)]
 for n,(label,arm,offset,seed) in enumerate(arms):
  root=Path(d)/label;roots[label]=root;folder=root/'smoke'/label;folder.mkdir(parents=True)
  write(folder/'arm_report.json',{'normal_shutdown':True,'issued_matches':4,'completed_matches':4,'optimizer_updates':32,'gpu_uuid':'uuid'+str(n),'replay':{'untrainable_records':0}})
  write(folder/'process_end.json',{'normal_shutdown':True});write(folder/'ready.json',{'initial_equal':True,'optimizer_fresh':True,'replay_fresh':True,'gpu_uuid':'uuid'+str(n),'gpu_name':'Tesla T4'});write(folder/'replay_drain.json',{'status':'passed','records':16,'expected_records':16,'untrainable_records':0})
  for i in range(offset,offset+4):
   kind=opponent(arm,i);lp=list(range(4)) if i%2==0 else list(range(4,8));fixed=[j for j in range(8) if j not in lp];other='H4' if kind=='H4' else 'FrozenL50';pol=['Learner' if j in lp else other for j in range(8)]
   adapter={'opponent_kind':kind,'trainable_players':lp,'replay_player_ids':lp,'outer_distribution_samples':0,'outer_model_inferences':0,'verified_opponent_weight_sha256':None if kind=='H4' else {'C0':C0_MODEL_SHA,'B26':B26_MODEL_SHA}[kind],'submitted_policy_calls':1,'frozen_players':fixed}
   ep={'status':'passed','generation':{'index':i,'arm':arm,'seed':seed+i,'learner_color':'Blue' if i%2==0 else 'Red','opponent_kind':kind,'opponent':{'Policy':other,'Weight':-1},'scenario_sha256':'b'*64},'adapter':adapter,'policy_map':pol,'outcome':{'0':1},'initial_state_sha256':'c'*64,'steps':1,'blocks':[{'file':'000.bz2','bytes':1,'sha256':hashlib.sha256(b'x').hexdigest(),'steps':1,'audit_passed':True}]}
   e=folder/'episodes'/f'{i:04d}';write(e/'episode.json',ep);(e/'000.bz2').write_bytes(b'x');write(e/'terminal_score_probe.json',{'legacy_outcome':{'0':1}});write(e/'terminal_teacher.json',{'schema':audit.CONTRACT_ID,'status':'passed','arm':'Ctrain','probe_sha256':'d'*64,'teacher_outcome':{'0':1},'legacy_outcome':{'0':1}});write(folder/'initial_contexts'/f'{i:04d}.json',{'seed':seed+i,'expected_seed':seed+i})
 pair=audit.audit({k:roots[k] for k in ('Ctrain','Pmix')},'paired');assert pair['episodes']==8 and not pair['main_release']
 result=audit.audit(roots,'all');assert result['episodes']==16 and len(set(result['gpu_uuids']))==4 and not result['main_release']
 (roots['Pmix']/'smoke/Pmix/episodes/0000/000.bz2').unlink()
 try:audit.audit(roots,'all');raise AssertionError('missing block accepted')
 except ValueError:pass
print('synthetic split audit: distinct GPU UUIDs accepted; missing raw block rejected')
