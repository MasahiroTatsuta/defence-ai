"""Release退避・照合済みの回収原票だけを手元から消す（ユーザー承認 2026-12-02「退避済みの原票を消す」）。
対象：N1探索・W2探索・W2追試・Q1探索・Q1追試・L1探索の runs/ 内で、Git対象外かつ台帳のSHAと一致するファイルだけ。
提出用ZIP・台帳・Git管理のファイルは消さない。消す前にReleaseのZIP（サイズ・SHA256 digest）を台帳と照合する。"""
import hashlib,json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
DIRS=['experiments/2026-11-23_n1-exploration','experiments/2026-11-23_w2-exploration','experiments/2026-11-23_w2-confirmation',
      'experiments/2026-11-24_q1-exploration','experiments/2026-11-24_q1-confirmation','experiments/2026-11-26_l1-exploration']
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<22),b''):h.update(b)
    return h.hexdigest()
members={};release=[]
for d in ('2026-11-24','2026-11-26'):
    l=json.loads((ROOT/f'experiments/{d}_run-archive/ledger.json').read_text());assert l['status']=='all_parts_verified'
    assets={a['name']:a for a in json.loads(subprocess.run(['gh','api',f"repos/{l['repo']}/releases/tags/{l['tag']}",'--jq','[.assets[]|{name,size,digest}]'],check=True,capture_output=True,text=True).stdout)}
    for p in l['parts'].values():
        a=assets[p['name']];assert a['size']==p['zip_bytes'] and a['digest']=='sha256:'+p['zip_sha256'],p['name']
        release.append(dict(tag=l['tag'],name=p['name'],bytes=a['size'],digest=a['digest']))
        members.update(p['members'])
targets=[]
for d in DIRS:
    for f in sorted((ROOT/d/'runs').rglob('*')):
        if not f.is_file():continue
        rel=str(f.relative_to(ROOT))
        if subprocess.run(['git','check-ignore','-q',rel],cwd=ROOT).returncode!=0:continue  # Git管理は残す
        m=members.get(rel);assert m is not None,('not in ledger',rel)
        assert f.stat().st_size==m['bytes'] and sha(f)==m['sha256'],('mismatch',rel)
        targets.append((rel,m))
print('verified',len(targets),'files',sum(m['bytes'] for _,m in targets),'bytes',flush=True)
if sys.argv[1:]!=['delete']:sys.exit(0)
for rel,_ in targets:(ROOT/rel).unlink()
for d in DIRS:  # 空になったdirだけ消す
    for p in sorted((ROOT/d/'runs').rglob('*'),key=lambda p:-len(p.parts)):
        if p.is_dir() and not any(p.iterdir()):p.rmdir()
(Path(__file__).parent/'pruned.json').write_text(json.dumps(dict(status='pruned_after_release_verification',at=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
    approval='user 2026-12-02: 退避済みの原票を消す (S3 confirmation720 launch disk check 12GiB)',release_assets=release,dirs=DIRS,
    files=len(targets),bytes=sum(m['bytes'] for _,m in targets),deleted={r:m for r,m in targets}),indent=0,ensure_ascii=False)+'\n')
print('deleted',len(targets))
