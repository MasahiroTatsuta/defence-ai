"""（2026-12-09）判定が出た探索6つ（E2L・EVF・RC・PD2・EV1・LC）の runs/ 内のGit対象外ファイル（回収原票）を、
dirごとに1つのZIPにして非公開Release runs-2026-12-09 へ上げ、取り直して全memberのSHAを照合し、合格した分だけ手元から消す。
ユーザー承認 2026-12-09「退避して消す（推奨）」（HG・LCC・EVFC・PD2C・RCC が起動前の空き容量の確認〈12GiB〉で止まったため）。
runs/ の外（凍結ZIP・候補ZIP・Git管理のファイル）は触らない。台帳 ledger.json だけをGitに入れる。
使い方: python3 -B archive.py run   （dirごとに build → upload → verify → 消去、途中で失敗したら止まる。済んだdirは飛ばす）"""
import hashlib,json,os,subprocess,sys,time,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
REPO='MasahiroTatsuta/defence-ai';TAG='runs-2026-12-09'
WORK=Path(os.environ.get('RUN_ARCHIVE_WORK','/private/tmp/defence-ai-run-archive'))
STORED=('.gz','.zip','.pth','.pt','.xz','.png','.jpg')
DIRS=['experiments/2026-12-05_e2-exploration','experiments/2026-12-05_evf-exploration','experiments/2026-12-06_rc-exploration',
      'experiments/2026-12-06_pd2-exploration','experiments/2026-12-05_ev1-exploration','experiments/2026-12-08_lc-exploration']
LIMIT=1_500_000_000
LEDGER=HERE/'ledger.json'
def sha(p,buf=1<<22):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        while c:=f.read(buf):h.update(c)
    return h.hexdigest()
def stamp():return time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
def ignored(path):
    out=subprocess.run(['git','ls-files','-o','-i','--exclude-standard','-z','--',path],cwd=ROOT,capture_output=True,check=True).stdout.decode().split('\0')
    return sorted(p for p in out if p and '__pycache__' not in p and (ROOT/p).is_file())
def gh(*a):return subprocess.run(['gh',*a,'-R',REPO],check=True,capture_output=True,text=True).stdout
def save(led):
    tmp=LEDGER.with_suffix('.tmp');tmp.write_text(json.dumps(led,indent=1,ensure_ascii=False)+'\n');tmp.replace(LEDGER)
def run():
    led=json.loads(LEDGER.read_text()) if LEDGER.exists() else dict(tag=TAG,repo=REPO,approval='user 2026-12-09: 退避して消す（推奨）',parts={})
    try:gh('release','view',TAG)
    except subprocess.CalledProcessError:
        gh('release','create',TAG,'--title','Run archive 2026-12-09 (E2L, EVF, RC, PD2, EV1, LC explorations: raw recoveries)','--latest=false',
           '--notes','Git-ignored raw recoveries under runs/ of six finished explorations; ledger in experiments/2026-12-09_run-archive/ledger.json. Local copies deleted after verification.')
    for i,d in enumerate(DIRS,1):
        key=str(i);part=led['parts'].get(key)
        if part and part.get('pruned'):continue
        if not part or 'verify' not in part:
            files=ignored(d+'/runs')
            assert files,d
            members={f:dict(sha256=sha(ROOT/f),bytes=(ROOT/f).stat().st_size) for f in files}
            assert sum(m['bytes'] for m in members.values())<LIMIT,d
            part=dict(name=f'{TAG}-part{i}.zip',dir=d,members=members)
            WORK.mkdir(parents=True,exist_ok=True);z=WORK/part['name']
            if z.exists():z.unlink()
            with zipfile.ZipFile(z,'x',allowZip64=True) as zz:
                for f,m in members.items():
                    assert sha(ROOT/f)==m['sha256'],f
                    zz.write(ROOT/f,f,compress_type=zipfile.ZIP_STORED if f.endswith(STORED) else zipfile.ZIP_DEFLATED)
            part['zip_sha256']=sha(z);part['zip_bytes']=z.stat().st_size;assert part['zip_bytes']<2_000_000_000
            gh('release','upload',TAG,str(z),'--clobber');part['uploaded_at']=stamp();z.unlink()
            v=WORK/'verify';v.mkdir(parents=True,exist_ok=True);p=v/part['name']
            if p.exists():p.unlink()
            gh('release','download',TAG,'-p',part['name'],'-D',str(v))
            assert sha(p)==part['zip_sha256'] and p.stat().st_size==part['zip_bytes']
            with zipfile.ZipFile(p) as zz:
                assert sorted(zz.namelist())==sorted(members)
                for f,m in members.items():
                    h=hashlib.sha256();n=0
                    with zz.open(f) as g:
                        while c:=g.read(1<<22):h.update(c);n+=len(c)
                    assert h.hexdigest()==m['sha256'] and n==m['bytes'],f
            p.unlink()
            part['verify']=dict(status='verified_from_release',at=stamp(),members=len(members),method='Releaseから取り直し、ZIPのSHA・大きさと全memberのSHA・大きさを台帳と照合')
            led['parts'][key]=part;save(led)
        for f,m in part['members'].items():   # 消す直前に手元のSHAが台帳と同じことを確かめる
            p=ROOT/f
            if not p.exists():continue
            assert subprocess.run(['git','check-ignore','-q',f],cwd=ROOT).returncode==0,('tracked',f)
            assert p.stat().st_size==m['bytes'] and sha(p)==m['sha256'],('changed',f)
            p.unlink()
        for q in sorted((ROOT/d/'runs').rglob('*'),key=lambda q:-len(q.parts)):
            if q.is_dir() and not any(q.iterdir()):q.rmdir()
        part['pruned']=dict(at=stamp(),files=len(part['members']),bytes=sum(m['bytes'] for m in part['members'].values()));save(led)
        print(part['name'],d,'zip',part['zip_bytes'],'members',len(part['members']),'pruned',part['pruned']['bytes'],flush=True)
    led['status']='all_parts_verified_and_pruned';save(led)
if __name__=='__main__':
    assert sys.argv[1:]==['run'];run()
