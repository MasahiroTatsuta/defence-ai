"""confirmation_18 の途中で止まった回収（退避した原票）と取り直した原票を照合する（experiments/2026-11-30_q2-exploration/compare_interrupted.py と同じ型）。
API snapshotは lastRunTime 以外の全項目一致、files/ は退避側の全ファイルが取り直し側と bytes 一致を要求する。"""
import hashlib,json
from pathlib import Path
J=Path(__file__).resolve().parent/'job01'
old,new=J/'recovered_interrupted_20261204T1047Z',J/'recovered'
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
out=dict(snapshot={},files_compared=0,files_new_only=0)
for n in ('status.json','notebook.ipynb','kernel-log.json','output-list.json'):
    out['snapshot'][n]=(old/n).read_bytes()==(new/n).read_bytes()
mo,mn=json.loads((old/'metadata.json').read_text()),json.loads((new/'metadata.json').read_text())
diff=sorted(k for k in set(mo)|set(mn) if mo.get(k)!=mn.get(k))
out['snapshot']['metadata.json_differing_keys']=diff
of={p.relative_to(old/'files'):p for p in (old/'files').rglob('*') if p.is_file()}
nf={p.relative_to(new/'files'):p for p in (new/'files').rglob('*') if p.is_file()}
bad=[str(r) for r,p in of.items() if r not in nf or h(p)!=h(nf[r])]
out.update(files_compared=len(of),files_new_only=len(set(nf)-set(of)),files_total_new=len(nf),mismatch=bad,
           listed=len(json.loads((new/'output-list.json').read_text())))
out['passed']=all(v for k,v in out['snapshot'].items() if k.endswith('.json') or k.endswith('.ipynb')) and diff==['lastRunTime'] and not bad and out['files_total_new']==out['listed']
(J/'interrupted_recovery_compare.json').write_text(json.dumps(out,indent=1)+'\n');print(json.dumps(out,indent=1))
assert out['passed']
