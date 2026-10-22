"""公開バッチ原票を無変更保存し、累計と直近明細を分けて集計。stdlibのみ。"""
import csv,hashlib,json,math,shutil,statistics
from collections import Counter
from datetime import datetime,timezone
from decimal import Decimal,localcontext
from pathlib import Path
HERE=Path(__file__).resolve().parent
NAMES={'R0':'learnerr0_e30_20261020.txt','R1':'learnerr1_e22_20261020.txt'}
def main():
 (HERE/'recovered').mkdir(exist_ok=True)
 summary=dict(recovered_utc=datetime.now(timezone.utc).isoformat(),identity_basis='Downloads filename only; submission ID/ZIP SHA/batch timestamp/opponent/seed unavailable',server_environment_verified=False,controlled_performance_samples_added=0,sources=[],agents={})
 rows=[]
 with localcontext() as context:
  context.prec=60
  for label,name in NAMES.items():
   src=Path.home()/'Downloads'/name;dst=HERE/'recovered'/name
   if src.exists():
    if dst.exists():assert src.read_bytes()==dst.read_bytes(),'refuse original overwrite'
    else:shutil.copy2(src,dst)
   raw=dst.read_bytes();data=json.loads(raw,parse_float=Decimal);plain=json.loads(raw)
   assert len(data)==11
   source=dict(agent=label,source=str(src),saved=str(dst.relative_to(HERE)),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),download_modified=datetime.fromtimestamp(dst.stat().st_mtime).astimezone().isoformat())
   summary['sources'].append(source)
   counts=Counter();sides={};reasons=Counter();scores=[];loss_alives=Counter()
   for i,m in enumerate(data[1:],1):
    own=m['own'];d=m['detail'];result=m['result'];assert own in ('Red','Blue') and result in ('Win','Lose','Draw')
    assert d['error'] is False and d['logs']=={} and d['endReason'] in ('ELIMINATION','TIMEUP')
    score=d['scores'][own];assert score.is_finite() and 0<=score<=1 and abs(sum(d['scores'].values())-1)<Decimal('1e-12')
    counts[result]+=1;sides.setdefault(own,Counter())[result]+=1;reasons[d['endReason']]+=1;scores.append(score)
    if result=='Lose':loss_alives[str(d['numAlives'][own])]+=1
    rows.append(dict(agent=label,index=i,own=own,result=result,own_score=str(score),own_alives=str(d['numAlives'][own]),opponent_alives=str(d['numAlives']['Blue' if own=='Red' else 'Red']),end_reason=d['endReason'],step_count=d['step_count'],finished_time=str(d['finishedTime']),error=False))
   mean=sum(scores)/len(scores);se=(sum((v-mean)**2 for v in scores)/(len(scores)-1)/len(scores)).sqrt()
   floats=[m['detail']['scores'][m['own']] for m in plain[1:]]
   assert math.isclose(float(mean),statistics.mean(floats),abs_tol=1e-14) and math.isclose(float(se),statistics.stdev(floats)/math.sqrt(len(floats)),abs_tol=1e-14)
   assert counts==Counter(m['result'] for m in plain[1:]) and len(sides)==2 and all(sum(x.values())==5 for x in sides.values())
   summary['agents'][label]=dict(public_rating=str(data[0]['score']),header_record=data[0]['record'],header_record_total=sum(data[0]['record'].values()),detail_count=len(scores),detail_record=dict(counts),sides=sides,mean_own_score=str(mean),descriptive_se=str(se),errors=0,end_reasons=reasons,loss_own_alives=loss_alives,header_detail_same_population_unverified=True)
  summary['R0_minus_R1_rating']=str(Decimal(summary['agents']['R0']['public_rating'])-Decimal(summary['agents']['R1']['public_rating']))
  summary['R0_minus_R1_descriptive_mean']=str(Decimal(summary['agents']['R0']['mean_own_score'])-Decimal(summary['agents']['R1']['mean_own_score']))
 (HERE/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
 with (HERE/'matches.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
