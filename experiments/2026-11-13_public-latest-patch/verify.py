"""回収器をimportせず全10行と原票/集計/比較/ZIPを別計算。"""
import csv,hashlib,json,math,statistics
from collections import Counter
from decimal import Decimal
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 s=read(HERE/'summary.json');p=HERE/s['raw_relative'];raw=p.read_bytes();assert sha(p)==s['raw_sha256'] and len(raw)==s['raw_bytes'] and Path(s['source']).read_bytes()==raw
 data=json.loads(raw);precise=json.loads(raw,parse_float=Decimal);ms=data[1:];rows=list(csv.DictReader((HERE/'matches.csv').open()));assert len(rows)==len(ms)==10
 assert str(precise[0]['score'])==s['public_rating'] and data[0]['record']==s['header_record'] and sum(data[0]['record'].values())==s['header_total']
 assert dict(Counter(m['result'] for m in ms))==s['detail_record'];scores=[];loss3=0
 for i,(r,m) in enumerate(zip(rows,ms),1):
  d=m['detail'];own=m['own'];assert int(r['index'])==i and r['own']==own and r['result']==m['result'] and r['error']==str(d['error'])
  assert float(r['own_score'])==d['scores'][own] and float(r['own_alives'])==d['numAlives'][own] and float(r['opponent_alives'])==d['numAlives']['Red' if own=='Blue' else 'Blue']
  assert r['end_reason']==d['endReason'] and int(r['step_count'])==d['step_count'] and float(r['wall_seconds'])==d['finishedTime']
  if not d['error']:scores.append(d['scores'][own])
  loss3+=m['result']=='Lose' and not d['error'] and d['numAlives'][own]>=3
 assert loss3==s['losses_with_at_least3_alive'] and sum(m['detail']['error'] for m in ms)==s['detail_errors']==0
 assert math.isclose(statistics.mean(scores),float(s['descriptive_mean_score']),abs_tol=1e-14) and math.isclose(statistics.stdev(scores)/math.sqrt(len(scores)),float(s['descriptive_SE']),abs_tol=1e-14)
 c=read(HERE/'comparison.json');old=read(ROOT/'experiments/2026-11-12_public-ready-patches/summary.json')['submissions']
 for name,r in c['comparisons'].items():assert Decimal(r['latest_minus_old'])==Decimal(s['public_rating'])-Decimal(old[name]['public_rating'])
 binding=read(HERE/'local_zip_binding.json');reference=None
 for f in binding['files']:
  x=Path(f['path']).read_bytes();assert len(x)==f['bytes'] and hashlib.sha256(x).hexdigest()==f['sha256']==binding['sha256']
  if reference is None:reference=x
  assert reference==x
 report=dict(status='passed',raw_files=1,raw_bytes=len(raw),all_detail_rows=10,errors=0,local_ZIP_bytes_equal=4,new_controlled_samples=0,server_identity_or_independent_matches_verified=False)
 (HERE/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
