"""保存済み原本だけから、未確定の赤青集約仮説の丸め感度を再検算。"""
from collections import Counter
from decimal import Decimal
import itertools,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
report=json.loads((HERE/'summary.json').read_text())
for name,item in report['agents'].items():
 path=HERE/item['raw_path']
 assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']
 raw=json.loads(path.read_bytes(),parse_float=Decimal)[1:];red=[m for m in raw if m['own']=='Red'];blue=[m for m in raw if m['own']=='Blue']
 compatible={mode:0 for mode in ('decimal_exact','float_exact','float_tie_tolerance_1e12')};near=0
 for order in itertools.permutations(blue):
  exact=[(r['detail']['scores']['Red']+b['detail']['scores']['Blue'])/2 for r,b in zip(red,order)]
  floats=[(float(r['detail']['scores']['Red'])+float(b['detail']['scores']['Blue']))/2 for r,b in zip(red,order)]
  near+=any(abs(x-.5)<=1e-12 for x in floats)
  for mode in compatible:
   values=exact if mode=='decimal_exact' else floats;eps=1e-12 if mode=='float_tie_tolerance_1e12' else 0
   count=Counter('win' if x>.5+eps else 'loss' if x<.5-eps else 'draw' for x in values)
   compatible[mode]+=all(count[k]==item['header_record_delta'][k] for k in ('win','loss','draw','nocontest'))
 report['aggregation_hypothesis'][name].update(decimal_exact_compatible=compatible['decimal_exact'],
  float_exact_compatible=compatible['float_exact'],float_with_1e12_tie_tolerance_compatible=compatible['float_tie_tolerance_1e12'],near_tie_pairings=near,
  conclusion='compatibility only; aggregation cause unconfirmed; inspect tie rounding sensitivity')
 print(name,compatible,'near_tie_pairings',near)
(HERE/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
