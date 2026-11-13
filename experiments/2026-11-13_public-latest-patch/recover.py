"""最新版の公開結果だけを無変更回収。ネットワーク/投稿/対戦/MLなし。"""
import csv,hashlib,json,shutil,zipfile
from collections import Counter
from datetime import datetime,timezone
from decimal import Decimal,localcontext
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
NAME='learnerr0_v120_20261112_ready';R0_SHA='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,v):(HERE/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def fingerprint(m):
 x=json.loads(json.dumps(m));x['detail'].pop('finishedTime',None);return json.dumps(x,sort_keys=True)
def rng_declarations(v):
 out=[]
 if isinstance(v,dict):
  for k,x in v.items():
   if 'seed' in k.lower():out.append(k)
   out.extend(rng_declarations(x))
 elif isinstance(v,list):
  for x in v:out.extend(rng_declarations(x))
 return out

def main():
 assert not (HERE/'summary.json').exists()
 source=Path.home()/'Downloads'/f'{NAME}.txt';dest=HERE/'recovered'/source.name;dest.parent.mkdir(exist_ok=True);assert not dest.exists();shutil.copy2(source,dest)
 assert source.read_bytes()==dest.read_bytes();data=json.loads(dest.read_bytes(),parse_float=Decimal);raw=json.loads(dest.read_bytes());header=data[0];matches=data[1:]
 assert len(matches)==10 and not rng_declarations(raw)
 rows=[];scores=[]
 for i,m in enumerate(matches,1):
  own=m['own'];d=m['detail'];assert own in ('Red','Blue') and m['result'] in ('Win','Lose','Draw') and type(d['error']) is bool
  assert abs(sum(d['scores'].values())-1)<Decimal('1e-12') and all(s.is_finite() for s in d['scores'].values())
  row=dict(index=i,own=own,result=m['result'],own_score=str(d['scores'][own]),own_alives=str(d['numAlives'][own]),opponent_alives=str(d['numAlives']['Red' if own=='Blue' else 'Blue']),end_reason=d['endReason'],step_count=d['step_count'],wall_seconds=str(d['finishedTime']),error=d['error']);rows.append(row)
  if not d['error']:scores.append(d['scores'][own])
 with localcontext() as c:
  c.prec=60;mean=sum(scores)/len(scores);se=(sum((x-mean)**2 for x in scores)/(len(scores)-1)/len(scores)).sqrt()
 with (HERE/'matches.csv').open('w',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 losses=[r for r in rows if r['result']=='Lose' and not r['error']]
 summary=dict(status='recovered_not_pooled',at=datetime.now(timezone.utc).isoformat(),name=NAME,source=str(source),raw_relative=str(dest.relative_to(HERE)),raw_sha256=sha(dest),raw_bytes=dest.stat().st_size,download_modified_utc=datetime.fromtimestamp(source.stat().st_mtime,timezone.utc).isoformat(),
  public_rating=str(header['score']),header_record=header['record'],header_total=sum(header['record'].values()),detail_count=len(matches),detail_record=dict(Counter(m['result'] for m in matches)),detail_errors=sum(m['detail']['error'] for m in matches),
  detail_colors={c:dict(Counter(m['result'] for m in matches if m['own']==c)) for c in ('Red','Blue')},descriptive_mean_score=str(mean),descriptive_SE=str(se),end_reasons=dict(Counter(m['detail']['endReason'] for m in matches)),losses_with_at_least3_alive=sum(Decimal(r['own_alives'])>=3 for r in losses),loss_own_alive_counts=dict(Counter(r['own_alives'] for r in losses)),header_and_detail_population_same=False,server_identity_environment_opponents_rng_and_match_dates_verified=False,new_controlled_samples=0,configured_rng_declarations=[])
 save('summary.json',summary)
 prior=ROOT/'experiments/2026-11-12_public-ready-patches';old=json.loads((prior/'summary.json').read_bytes())['submissions'];comparisons={}
 for name,s in old.items():
  path=prior/s['source']['saved'];assert sha(path)==s['source']['sha256'];items=json.loads(path.read_bytes())[1:]
  a=Counter(fingerprint(m) for m in raw[1:]);b=Counter(fingerprint(m) for m in items)
  comparisons[name]=dict(old_public_rating=s['public_rating'],latest_minus_old=str(Decimal(summary['public_rating'])-Decimal(s['public_rating'])),semantic_detail_overlap_ignoring_wall_time=sum((a&b).values()),comparison_is_paired=False,rating_delta_is_code_effect=False)
 save('comparison.json',dict(latest_name=NAME,comparisons=comparisons,independent_public_match_count_unknown=True))
 bindings=[]
 for p in [ROOT/'submissions'/f'{NAME}.zip',ROOT/'submissions/learnerr0_v120_20261111_ready.zip',ROOT/'submissions/learnerr0_e30_20261105_ready.zip',Path.home()/'Desktop'/f'{NAME}.zip']:
  assert sha(p)==R0_SHA and p.stat().st_size==4538975
  with zipfile.ZipFile(p) as z:assert len(z.namelist())==13 and z.testzip() is None and all(Path(n).name==n for n in z.namelist())
  bindings.append(dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)))
 save('local_zip_binding.json',dict(status='all4_local_R0_ZIP_bytes_equal',sha256=R0_SHA,files=bindings,server_ZIP_SHA_verified=False,G1_uploaded=False))
 print(json.dumps({k:summary[k] for k in ('public_rating','detail_record','detail_errors','losses_with_at_least3_alive','descriptive_mean_score','descriptive_SE')}))

if __name__=='__main__':main()
