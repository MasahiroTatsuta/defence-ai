"""本学習raw照合候補の成功・物理改変・未登録prune拒否を模擬検査。"""
import hashlib,json,tempfile
from pathlib import Path
import main_episode_audit as m
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v))
m.validated_utilities=lambda _:None;m.digest=lambda _:'probe-hash'
with tempfile.TemporaryDirectory() as d:
 outputs={}
 for arm in ('Ctrain','Pmix'):
  out=Path(d)/arm;outputs[arm]=out;folder=out/'main'/arm;gpu='uuid-'+arm
  save(folder/'arm_report.json',{'normal_shutdown':True,'issued_matches':16,'completed_matches':16,'optimizer_updates':1000,'epoch':3,'elapsed_seconds':10800,'gpu_uuid':gpu,'replay':{'untrainable_records':0}})
  save(folder/'process_end.json',{'normal_shutdown':True});save(folder/'ready.json',{'initial_equal':True,'optimizer_fresh':True,'replay_fresh':True,'gpu_uuid':gpu,'gpu_name':'Tesla T4','workers':[{'initial_equal':True,'cuda':False,'threads':1,'tensors':315} for _ in range(2)]});save(folder/'replay_drain.json',{'status':'passed','records':64,'expected_records':64,'untrainable_records':0})
  for idx in range(16):
   kind=m.opponent(arm,idx);policy='H4' if kind=='H4' else 'FrozenL50';epdir=folder/'episodes'/f'{idx:04d}';blob=b'synthetic';block={'file':'0000.bz2','bytes':len(blob),'sha256':hashlib.sha256(blob).hexdigest(),'steps':1,'audit_passed':True}
   adapter={'opponent_kind':kind,'trainable_players':[0,1,2,3],'replay_player_ids':[0,1,2,3],'outer_distribution_samples':0,'outer_model_inferences':0,'verified_opponent_weight_sha256':None if kind=='H4' else {'C0':m.C0_MODEL_SHA,'B26':m.B26_MODEL_SHA}[kind],'submitted_policy_calls':1,'frozen_players':[4,5,6,7]}
   ep={'status':'passed','generation':{'index':idx,'arm':arm,'mode':'main','seed':27812000+idx,'learner_color':'Blue' if idx%2==0 else 'Red','opponent_kind':kind,'opponent':{'Policy':policy,'Weight':-1},'scenario_sha256':'scenario'+str(idx)},'adapter':adapter,'policy_map':['Learner']*4+[policy]*4,'outcome':'same','initial_state_sha256':'initial'+str(idx),'blocks':[block],'steps':1}
   path=epdir/'episode.json';save(path,ep);(epdir/'0000.bz2').write_bytes(blob)
   save(epdir/'terminal_score_probe.json',{'legacy_outcome':'same'});save(epdir/'terminal_teacher.json',{'schema':m.CONTRACT_ID,'status':'passed','arm':'Ctrain','probe_sha256':'probe-hash','teacher_outcome':'same','legacy_outcome':'same'});save(folder/'initial_contexts'/f'{idx:04d}.json',{'seed':27812000+idx,'expected_seed':27812000+idx})
   if idx==7:
    save(epdir/'retention.json',{'status':'audited_tensor_cache_pruned','episode_sha256':m.sha(path),'blocks':[block]});(epdir/'0000.bz2').unlink()
 result=m.audit(outputs);assert result['counts']=={'Ctrain':16,'Pmix':16} and result['common_scenarios']==16 and result['pruned_blocks']==2
 bad=outputs['Pmix']/'main/Pmix/episodes/0000/episode.json';v=m.read(bad);v['initial_state_sha256']='changed';save(bad,v)
 try:m.audit(outputs);raise AssertionError('changed common physics accepted')
 except ValueError:pass
 v['initial_state_sha256']='initial0';save(bad,v);missing=outputs['Pmix']/'main/Pmix/episodes/0001/0000.bz2';missing.unlink()
 try:m.audit(outputs);raise AssertionError('unregistered missing block accepted')
 except ValueError:pass
print('main raw audit: 32 synthetic episodes, pruning receipts; physics change and missing block rejected')
