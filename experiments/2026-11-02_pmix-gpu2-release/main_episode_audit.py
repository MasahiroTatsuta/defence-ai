"""本学習2群のraw episode・教師・相手・保持原票をhost側で再照合。"""
import hashlib,json,math,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];sys.path[:0]=[str(ROOT),str(H.parent/'2026-11-02_pmix-source-prep')]
from pmix_route import opponent,C0_MODEL_SHA,B26_MODEL_SHA
from src.terminal_teacher_raw import validated_utilities,CONTRACT_ID
from src.terminal_teacher import digest
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def audit(outputs):
 if set(outputs)!={'Ctrain','Pmix'}:raise ValueError('main requires both fixed roles')
 physics={};gpu=[];counts={};retained=pruned=0
 for arm in ('Ctrain','Pmix'):
  folder=Path(outputs[arm])/'main'/arm;report=read(folder/'arm_report.json');end=read(folder/'process_end.json');ready=read(folder/'ready.json');drain=read(folder/'replay_drain.json')
  n=report.get('completed_matches');issued=report.get('issued_matches')
  elapsed=report.get('elapsed_seconds')
  if type(n) is not int or n<16 or n!=issued or type(report.get('optimizer_updates')) is not int or report['optimizer_updates']<1000 or type(report.get('epoch')) is not int or report['epoch']<3 or type(elapsed) not in (int,float) or not math.isfinite(elapsed) or elapsed<10800 or report.get('normal_shutdown') is not True or end.get('normal_shutdown') is not True or report.get('replay',{}).get('untrainable_records')!=0:raise ValueError('main work or shutdown incomplete')
  if any(ready.get(k) is not True for k in ('initial_equal','optimizer_fresh','replay_fresh')) or len(ready.get('workers',[]))!=2 or report.get('gpu_uuid') in (None,'','None') or report['gpu_uuid']!=ready.get('gpu_uuid') or 'T4' not in ready.get('gpu_name',''):raise ValueError('main initial/GPU readiness differs')
  if any(w.get('initial_equal') is not True or w.get('cuda') is not False or w.get('threads')!=1 or w.get('tensors')!=315 for w in ready['workers']):raise ValueError('worker initialization differs')
  if drain.get('status')!='passed' or drain.get('records')!=4*n or drain.get('expected_records')!=4*n or drain.get('untrainable_records')!=0:raise ValueError('main replay drain differs')
  paths=sorted((folder/'episodes').glob('*/episode.json'));seen=set()
  if len(paths)!=n:raise ValueError('main episode count differs')
  for path in paths:
   e=read(path);g=e['generation'];idx=g['index'];seen.add(idx)
   if type(idx) is not int or idx not in range(n) or g.get('arm')!=arm or g.get('mode')!='main' or g.get('seed')!=27812000+idx or g.get('learner_color')!=('Blue' if idx%2==0 else 'Red'):raise ValueError('main index/seed/color differs')
   kind=opponent(arm,idx);ad=e['adapter'];pol=e['policy_map'];expected='H4' if kind=='H4' else 'FrozenL50'
   if e.get('status')!='passed' or g.get('opponent_kind')!=kind or ad.get('opponent_kind')!=kind or len(pol)!=8 or pol.count('Learner')!=4 or pol.count(expected)!=4 or g['opponent']['Policy']!=expected or g['opponent']['Weight']!=-1:raise ValueError('main opponent assignment differs')
   learners=[i for i,v in enumerate(pol) if v=='Learner']
   if sorted(ad['trainable_players'])!=learners or sorted(ad['replay_player_ids'])!=learners or ad['outer_distribution_samples']!=0 or ad['outer_model_inferences']!=0:raise ValueError('main replay/adapter differs')
   if kind!='H4':
    if ad.get('verified_opponent_weight_sha256')!={'C0':C0_MODEL_SHA,'B26':B26_MODEL_SHA}[kind] or ad.get('submitted_policy_calls',0)<1 or len(ad['frozen_players'])!=4:raise ValueError('main fixed opponent differs')
   elif ad.get('verified_opponent_weight_sha256') is not None:raise ValueError('unexpected H4 weight')
   teacher=read(path.parent/'terminal_teacher.json');probe=read(path.parent/'terminal_score_probe.json');validated_utilities(probe)
   if teacher.get('schema')!=CONTRACT_ID or teacher.get('status')!='passed' or teacher.get('arm')!='Ctrain' or teacher.get('probe_sha256')!=digest(probe) or teacher['teacher_outcome']!=teacher['legacy_outcome'] or teacher['legacy_outcome']!=probe['legacy_outcome'] or e['outcome']!=teacher['legacy_outcome']:raise ValueError('main teacher/probe differs')
   context=read(folder/'initial_contexts'/f'{idx:04d}.json')
   if context.get('seed')!=g['seed'] or context.get('expected_seed')!=g['seed']:raise ValueError('main actual seed differs')
   blocks=e.get('blocks');receipt_path=path.parent/'retention.json';receipt=read(receipt_path) if receipt_path.exists() else None
   if not isinstance(blocks,list) or not blocks or type(e.get('steps')) is not int or e['steps']<=0 or sum(x.get('steps',0) for x in blocks)!=e['steps']:raise ValueError('main episode blocks differ')
   if receipt and (receipt.get('status')!='audited_tensor_cache_pruned' or receipt.get('episode_sha256')!=sha(path) or receipt.get('blocks')!=blocks):raise ValueError('main pruning receipt differs')
   names=set()
   for block in blocks:
    name=block['file'];rel=Path(name)
    if rel.is_absolute() or len(rel.parts)!=1 or name in names or type(block.get('steps')) is not int or block['steps']<=0 or block.get('audit_passed') is not True:raise ValueError('main invalid block metadata')
    names.add(name);blob=path.parent/rel
    if blob.exists():
     if not blob.is_file() or blob.stat().st_size!=block['bytes'] or sha(blob)!=block['sha256']:raise ValueError('main retained block changed')
     retained+=1
    elif receipt is None:raise ValueError('main block missing without pruning receipt')
    else:pruned+=1
   physics[(arm,idx)]=(g['scenario_sha256'],e['initial_state_sha256'])
  if seen!=set(range(n)):raise ValueError('main duplicate or missing indexes')
  if list((folder/'numeric_diagnostics').rglob('failure.json')) or list((folder/'episodes').glob('*/failure.json')):raise ValueError('main failure evidence exists')
  gpu.append((ready['gpu_name'],ready['gpu_uuid']));counts[arm]=n
 if gpu[0][0]!=gpu[1][0] or gpu[0][1]==gpu[1][1]:raise ValueError('main GPU model/UUID mismatch')
 common=min(counts.values())
 if any(physics[('Ctrain',i)]!=physics[('Pmix',i)] for i in range(common)):raise ValueError('main common initial physics differs')
 return {'status':'main_episode_files_checked','counts':counts,'common_scenarios':common,'retained_blocks':retained,'pruned_blocks':pruned,'gpu_model':gpu[0][0],'gpu_uuids':[x[1] for x in gpu],'performance_samples_added':0,'main_release':False}
