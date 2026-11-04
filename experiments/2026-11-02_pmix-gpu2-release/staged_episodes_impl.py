"""回収済みの実episode/teacher/context/reportを照合。解放票は発行しない。"""
import hashlib,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'2026-11-02_pmix-source-prep'))
from pmix_route import opponent,C0_MODEL_SHA,B26_MODEL_SHA
ROOT=H.parents[1];sys.path.insert(0,str(ROOT))
from src.terminal_teacher_raw import validated_utilities, CONTRACT_ID
from src.terminal_teacher import digest

def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit(outputs,stage):
 arms=(('Ctrain','Ctrain',0,27810000),('Pmix','Pmix',0,27810000),('Pmix-route0','Pmix',0,27810004),('Pmix-route4','Pmix',4,27810004))
 if stage=='paired':arms=arms[:2]
 elif stage!='all':raise ValueError('invalid audit stage')
 if set(outputs)!={a[0] for a in arms}:raise ValueError('wrong stage arms')
 physics={};uuids=[];gpu_names=[];count=0
 for label,arm,offset,seedbase in arms:
  folder=Path(outputs[label])/'smoke'/label;report=read(folder/'arm_report.json');end=read(folder/'process_end.json');ready=read(folder/'ready.json');drain=read(folder/'replay_drain.json')
  if report.get('normal_shutdown') is not True or end.get('normal_shutdown') is not True or report.get('issued_matches')!=4 or report.get('completed_matches')!=4 or type(report.get('optimizer_updates')) is not int or report['optimizer_updates']<32:raise ValueError('incomplete arm: '+label)
  if any(ready.get(k) is not True for k in ('initial_equal','optimizer_fresh','replay_fresh')):raise ValueError('initial state not verified')
  if report.get('gpu_uuid') in (None,'','None') or report['gpu_uuid']!=ready.get('gpu_uuid'):raise ValueError('GPU mismatch')
  uuids.append(report['gpu_uuid']);gpu_names.append(ready['gpu_name'])
  if drain.get('status')!='passed' or drain.get('records')!=16 or drain.get('expected_records')!=16 or drain.get('untrainable_records')!=0 or report['replay']['untrainable_records']!=0:raise ValueError('replay drain mismatch')
  paths=sorted((folder/'episodes').glob('*/episode.json'))
  if len(paths)!=4:raise ValueError('wrong episode count')
  seen=set()
  for p in paths:
   e=read(p);g=e['generation'];idx=g['index'];seen.add(idx)
   if type(idx) is not int or idx not in range(offset,offset+4) or g['arm']!=arm or g['seed']!=seedbase+idx or g['learner_color']!=('Blue' if idx%2==0 else 'Red'):raise ValueError('route metadata mismatch')
   kind=opponent(arm,idx);ad=e['adapter'];pol=e['policy_map']
   if g.get('opponent_kind')!=kind or ad.get('opponent_kind')!=kind or e.get('status')!='passed' or len(pol)!=8 or pol.count('Learner')!=4:raise ValueError('opponent or learner mismatch')
   expected='H4' if kind=='H4' else 'FrozenL50'
   if pol.count(expected)!=4 or g['opponent']['Policy']!=expected or g['opponent']['Weight']!=-1:raise ValueError('opponent policy mismatch')
   learners=[i for i,v in enumerate(pol) if v=='Learner']
   if sorted(ad['trainable_players'])!=learners or sorted(ad['replay_player_ids'])!=learners or ad['outer_distribution_samples']!=0 or ad['outer_model_inferences']!=0:raise ValueError('replay or adapter mismatch')
   if kind!='H4':
    if ad.get('verified_opponent_weight_sha256')!={'C0':C0_MODEL_SHA,'B26':B26_MODEL_SHA}[kind] or ad.get('submitted_policy_calls',0)<1 or len(ad['frozen_players'])!=4:raise ValueError('frozen model evidence mismatch')
   elif ad.get('verified_opponent_weight_sha256') is not None:raise ValueError('unexpected H4 weight')
   teacher=read(p.parent/'terminal_teacher.json')
   probe=read(p.parent/'terminal_score_probe.json');validated_utilities(probe)
   if teacher.get('schema')!=CONTRACT_ID or teacher.get('status')!='passed' or teacher.get('arm')!='Ctrain' or teacher.get('probe_sha256')!=digest(probe) or teacher['teacher_outcome']!=teacher['legacy_outcome'] or teacher['legacy_outcome']!=probe['legacy_outcome'] or e['outcome']!=teacher['legacy_outcome']:raise ValueError('teacher mismatch')
   context=read(folder/'initial_contexts'/f'{idx:04d}.json')
   if context['seed']!=g['seed'] or context['expected_seed']!=g['seed']:raise ValueError('actual seed mismatch')
   blocks=e['blocks']
   if not isinstance(blocks,list) or not blocks or type(e.get('steps')) is not int or e['steps']<=0:raise ValueError('episode blocks missing')
   if sum(x.get('steps',0) for x in blocks)!=e['steps']:raise ValueError('episode step count mismatch')
   names=set()
   for block in blocks:
    name=block['file'];rel=Path(name)
    if rel.is_absolute() or len(rel.parts)!=1 or name in names or type(block.get('steps')) is not int or block['steps']<=0 or block.get('audit_passed') is not True:raise ValueError('invalid episode block')
    names.add(name);f=p.parent/rel
    if not f.is_file() or f.stat().st_size!=block['bytes'] or sha(f)!=block['sha256']:raise ValueError('episode block missing or altered')
   if label in ('Ctrain','Pmix'):physics[(label,idx)]=(g['scenario_sha256'],e['initial_state_sha256'])
   count+=1
  if seen!=set(range(offset,offset+4)):raise ValueError('duplicate or missing indexes')
 if len(set(gpu_names))!=1 or 'T4' not in gpu_names[0] or any(physics[('Ctrain',i)]!=physics[('Pmix',i)] for i in range(4)):raise ValueError('same GPU model/scenario/physics mismatch')
 return {'status':'episode_files_checked','episodes':count,'gpu_uuids':uuids,'gpu_model':gpu_names[0],'performance_samples_added':0,'api_authenticity_verified':False,'main_release':False}
