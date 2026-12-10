"""凍結外の道具：回収が `lastRunTime` の食い違い（refuse overwrite of original API snapshot）で止まった attempt を、HANDOFF の手順で直す。
1) 同じ kernel の出力ファイルを全部、別の置き場へ取り直す（GETのみ）。2) 途中まで回収したファイルと bytes が全部一致することを確かめる。
3) controller を1秒未満だけ一時停止（SIGSTOP）して、途中の原票を消さずに recovered_interrupted_<UTC>/ へ移し、取り直した分を recovered/files に入れて再開（SIGCONT）。
記録（metadata 等）・inventory・Host独立検査は controller 自身の回収が行う。使い方：python3 -B tools/refetch_interrupted.py <run dir>/runs/<attempt> <controller pid>"""
import hashlib,json,os,signal,shutil,sys,time,urllib.request
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
attempt=Path(sys.argv[1]).resolve();pid=int(sys.argv[2]);job=attempt/'job01'
sys.path.insert(0,str(attempt.parents[1]));sys.path.insert(1,str(ROOT/'kaggle_nb'))   # 実行dirの transport（凍結版）を使う
from transport import token,fetch_files
slug=json.loads((job/'execution.json').read_text())['slug'];rec=job/'recovered'
assert (attempt/'recovery_error.json').exists() and not (attempt/'recovery_done.json').exists()
ts=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');stage=job/f'refetch_{ts}';stage.mkdir()
files,_=fetch_files('masahirotatsuta',slug,token());log=[]
for item in files:
    name=item.get('fileName') or item['fileNameNullable'];assert not Path(name).is_absolute() and '..' not in Path(name).parts
    p=stage/'files'/name;p.parent.mkdir(parents=True,exist_ok=True)
    for k in range(5):
        try:
            with urllib.request.urlopen(item.get('url') or item['urlNullable'],timeout=120) as r:data=r.read()
            break
        except OSError as e:
            log.append(dict(file=name,try_=k,error=type(e).__name__));time.sleep(3)
    else:raise SystemExit('download failed: '+name)
    p.write_bytes(data)
got={str(p.relative_to(stage/'files')):p for p in (stage/'files').rglob('*') if p.is_file()}
assert len(got)==len(files)
old={str(p.relative_to(rec/'files')):p for p in (rec/'files').rglob('*') if p.is_file() and not p.name.endswith('.downloading')} if (rec/'files').exists() else {}
mismatch=[n for n,p in old.items() if n not in got or sha(p.read_bytes())!=sha(got[n].read_bytes())]
assert not mismatch,mismatch[:5]
(job/f'refetch_log_{ts}.json').write_text(json.dumps(dict(slug=slug,files=len(files),retries=log,at=ts),indent=1)+'\n')
os.kill(pid,signal.SIGSTOP)
try:
    rec.rename(job/f'recovered_interrupted_{ts}');rec.mkdir();(stage/'files').rename(rec/'files')
finally:os.kill(pid,signal.SIGCONT)
stage.rmdir()
oldmeta=job/f'recovered_interrupted_{ts}'/'metadata.json'
(job/f'interrupted_recovery_compare_{ts}.json').write_text(json.dumps(dict(slug=slug,interrupted_files=len(old),refetched_files=len(got),mismatched=0,
    interrupted_dir=f'recovered_interrupted_{ts}',note='途中の原票は消さずに退避。記録・inventory・Host独立検査は controller 自身の回収が行う'),ensure_ascii=False,indent=1)+'\n')
print(slug,'interrupted',len(old),'refetched',len(got),'mismatch 0',ts)
