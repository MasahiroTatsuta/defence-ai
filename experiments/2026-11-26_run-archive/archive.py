"""（2026-11-26：Q1探索・追試・実ZIP7、L1探索）完了した実行dirのGit対象外ファイル（回収原票・凍結ZIP・提出ZIP）を2GB未満のZIPに分け、非公開GitHub Release へ上げて取り直し照合する。
手元のファイルは消さない（消すのはユーザーが指示した範囲だけ、AGENTS.md）。台帳（ledger.json）だけをGitに入れる。
使い方: python3 -B archive.py run   （build → upload → verify、途中で失敗したら止まる）"""
import hashlib,json,os,subprocess,sys,time,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
REPO='MasahiroTatsuta/defence-ai';TAG='runs-2026-11-26'
WORK=Path(os.environ.get('RUN_ARCHIVE_WORK','/private/tmp/defence-ai-run-archive'))
STORED=('.gz','.zip','.pth','.pt','.xz','.png','.jpg')
PARTS={1:['experiments/2026-11-24_q1-exploration','experiments/2026-11-24_q1-confirmation'],
       2:['experiments/2026-11-24_q1-source','experiments/2026-11-25_q1-zip7','submissions/learnerr0_q1_v120_20261125_experimental.zip','experiments/2026-11-26_l1-source','experiments/2026-11-26_l1-exploration']}
LIMIT=1_500_000_000
def sha(p,buf=1<<22):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        while c:=f.read(buf):h.update(c)
    return h.hexdigest()
def stamp():return time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
def ignored(path):
    out=subprocess.run(['git','ls-files','-o','-i','--exclude-standard','-z','--',path],cwd=ROOT,capture_output=True,check=True).stdout.decode().split('\0')
    return sorted(p for p in out if p and '__pycache__' not in p and (ROOT/p).is_file())
def plan():
    parts={}
    for i,paths in PARTS.items():
        files=[f for p in paths for f in ignored(p)]
        members={f:dict(sha256=sha(ROOT/f),bytes=(ROOT/f).stat().st_size) for f in files}
        assert sum(m['bytes'] for m in members.values())<LIMIT,i
        parts[i]=dict(name=f'{TAG}-part{i}.zip',paths=paths,members=members)
    return parts
def build(i,part):
    WORK.mkdir(parents=True,exist_ok=True);z=WORK/part['name']
    if z.exists():z.unlink()
    with zipfile.ZipFile(z,'x',allowZip64=True) as zz:
        for f,m in part['members'].items():
            assert sha(ROOT/f)==m['sha256'],f
            zz.write(ROOT/f,f,compress_type=zipfile.ZIP_STORED if f.endswith(STORED) else zipfile.ZIP_DEFLATED)
    part['zip_sha256']=sha(z);part['zip_bytes']=z.stat().st_size;assert part['zip_bytes']<2_000_000_000
    return z
def gh(*a):return subprocess.run(['gh',*a,'-R',REPO],check=True,capture_output=True,text=True).stdout
def verify(part):
    d=WORK/'verify';d.mkdir(parents=True,exist_ok=True);p=d/part['name']
    if p.exists():p.unlink()
    gh('release','download',TAG,'-p',part['name'],'-D',str(d))
    assert sha(p)==part['zip_sha256']
    with zipfile.ZipFile(p) as zz:
        assert sorted(zz.namelist())==sorted(part['members']) and zz.testzip() is None
        for f,m in part['members'].items():
            h=hashlib.sha256()
            with zz.open(f) as g:
                while c:=g.read(1<<22):h.update(c)
            assert h.hexdigest()==m['sha256'],f
    p.unlink();return dict(status='verified_from_release',at=stamp(),members=len(part['members']))
def run():
    parts=plan()
    try:gh('release','view',TAG)
    except subprocess.CalledProcessError:
        gh('release','create',TAG,'--title','Run archive 2026-11-26 (Q1 exploration/confirmation/actual ZIP7, L1 exploration)','--notes','Git-ignored raw recoveries and frozen ZIPs; ledger in experiments/2026-11-26_run-archive/ledger.json. Local copies kept.')
    for i,part in parts.items():
        z=build(i,part);gh('release','upload',TAG,str(z),'--clobber');part['uploaded_at']=stamp()
        part['verify']=verify(part);z.unlink()
        print(part['name'],part['zip_bytes'],len(part['members']),'verified',flush=True)
    (HERE/'ledger.json').write_text(json.dumps(dict(status='all_parts_verified',tag=TAG,repo=REPO,local_copies_kept=True,parts=parts),indent=1,ensure_ascii=False)+'\n')
if __name__=='__main__':
    assert sys.argv[1:]==['run'];run()
