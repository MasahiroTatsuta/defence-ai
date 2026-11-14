"""s1_check.pyのローカル検査（新対戦0）。G1探索のR0実試合の原票（calls/legal入力・実basis）から、
S1参照に従った合成のS1記録を作り、s1_checkが合格すること・改ざんを検出することを確かめる。native記録の正しさの保証ではない。"""
import copy,glob,hashlib,json,lzma,math,shutil,sys,tempfile
from pathlib import Path
from common import HERE,ROOT,save
sys.path.insert(0,str(HERE/'helpers'))
from s1_check import verify,nearest,angle
from s1_reference import StrikerSwitch,Aircraft
EXP=ROOT/'experiments/2026-11-15_g1-exploration'
def ac(v):return Aircraft(v['name'],tuple(v['p']),tuple(v['v']),v['ammo'])
def synth(src,dest,variant,k,tamper=None):
 dest.mkdir();shutil.copy2(src/'calls.jsonl.xz',dest/'calls.jsonl.xz')
 card=json.loads((src/'card.json').read_text());card['variant']=variant;save(dest/'card.json',card)
 sw={};out=[];changed=0
 for line in lzma.open(src/'g1_legal.jsonl.xz','rt'):
  r=json.loads(line);assert r['G1'] is False
  del r['G1'];r['S1']=True;s=r['input'];inc=r['nn_action']
  d=sw.setdefault(r['agent'],StrikerSwitch(k)).step(s['t'],s['own'],[ac(f) for f in s['friends']],ac(s['escort']),[(tuple(p),tuple(v)) for p,v in s['enemies']],s['own_mws'])
  d=json.loads(json.dumps(d));d.update(nn_turn=inc['turn'],applied_turn=inc['turn']);applied=dict(inc)
  if d['intervenes']:
   wanted=[math.cos(d['bearing'])*a+math.sin(d['bearing'])*b for a,b in zip(*r['team_basis'])]
   rel=math.atan2(sum(a*b for a,b in zip(wanted,r['body_basis'][1])),sum(a*b for a,b in zip(wanted,r['body_basis'][0])))
   applied['turn']=nearest(r['turn_table'],rel,inc['turn']);d.update(body_relative_bearing=rel,applied_turn=applied['turn'])
   delta=r['turn_table'][applied['turn']];direction=[math.cos(delta)*a+math.sin(delta)*b for a,b in zip(*r['body_basis'])]
   az=math.atan2(direction[1],direction[0]);r['last_action_obs'][0]=az;r['dstDir']=[math.cos(az),math.sin(az),0.];changed+=applied['turn']!=inc['turn']
  r['decision']=d;r['applied_action']=applied;out.append(r)
 if tamper=='turn':
  i=next(i for i,r in enumerate(out) if r['decision']['intervenes']);out[i]['applied_action']['turn']=(out[i]['applied_action']['turn']+1)%11
 if tamper=='role':
  i=next(i for i,r in enumerate(out) if r['decision']['strikers']);out[i]['decision']['strikers']=['X']
 raw=b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in out)
 with lzma.open(dest/'s1_legal.jsonl.xz','wb') as f:f.write(raw)
 save(dest/'s1_probe_manifest.json',dict(status='closed',mode='normal',records=len(out),RNG_checks=len(out),stream=dict(uncompressed_sha256=hashlib.sha256(raw).hexdigest(),uncompressed_bytes=len(raw)),
  modules={'SubmissionAgent.R8ContestPyAgentSample01':dict(S1=True,strikers=k)},Agent_Source_bytes_changed=False,extra_NN_calls=0,extra_shot_gate_evaluations=0))
 return changed
def main():
 srcs=sorted(Path(p).parent for p in glob.glob(str(EXP/'runs/*/job01/recovered/files/*/matches/*_R0_normal/g1_legal.jsonl.xz')))[:8]
 res=[]
 with tempfile.TemporaryDirectory() as tmp:
  for i,src in enumerate(srcs):
   for variant,k in (('S1a',1),('S1b',2)):
    d=Path(tmp)/f'{i}_{variant}';changed=synth(src,d,variant,k);rep=verify(d)
    assert rep['status']=='passed' and rep['actual_turn_changes']==changed>0 and rep['STRIKE_calls']>0
    res.append(dict(card=src.name,variant=variant,records=rep['records'],turn_changes=changed,STRIKE=rep['STRIKE_calls'],modes=rep['mode_counts']))
  for tamper in ('turn','role'):
   d=Path(tmp)/('tamper_'+tamper);synth(srcs[0],d,'S1b',2,tamper)
   try:verify(d);raise SystemExit('tamper not detected: '+tamper)
   except AssertionError:pass
 save(HERE/'check_selftest.json',dict(status='passed',synthetic_cases=res,tamper_detected=['turn','role'],note='合成記録によるs1_checkの自己検査。native記録の保証ではない'))
 print(json.dumps(res[:2],ensure_ascii=False),len(res))
if __name__=='__main__':main()
