"""slot_gate.py と、それを組み込んだ launch.py・platform_api.py（この実行dirの凍結するbytesそのもの）の手元検査。新しい対戦0、POST0、通信0。
slot_gate の ROOT・EXPERIMENTS・SHARED・HERE を一時dirへ差し替え、偽の実行dir・lock・attempt を作って確かめる（この実行dirの runs/・live/ と本物の共有の写しには書かない）。
(1) 手元の数え：lock を握られた実行dirと自分の dir の、POST済み・未回収・時間内の attempt だけを数える（回収済み・lock の無い dir・期限切れ・POST前は数えない）。
    数＋要る枠が5を超えると一覧を取らずに BlockingIOError、5以下なら 'list'。
(2) 429の共有：429（Retry-After 30）で backoff.json が120秒先になり、その間は枠が空いていても一覧を取らない。500 では backoff を書かない。
(3) 一覧の共有：120秒以内は写しを使い（取得は1回）、写しの後にどこかで post_once.lock が作られる・120秒を過ぎると取り直す。取り直しの途中の失敗は写しを消したまま残す。
(4) launch.post：手元で満杯なら live_slots を呼ばず、一覧の失敗の連続回数（LISTING_FAILURES）も増やさず、attempt dir も作らない。
    空いていれば live_slots まで進む。platform_api.live_slots は共有の一覧（shared_kernel_listing）を通る。
出力 slot_gate_checks.json。"""
import fcntl,json,os,shutil,sys,tempfile,time,urllib.error
from email.message import Message
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import slot_gate as G
from common import save,sha


def http_error(code,retry_after=None):
    h=Message()
    if retry_after is not None:h['Retry-After']=retry_after
    return urllib.error.HTTPError('https://x/kernels/list',code,'err',h,None)


def attempt(d,name,*,posted=True,recovered=False,age=0,session=21600):
    a=d/'runs'/name;(a/'job01').mkdir(parents=True)
    (a/'job.json').write_text(json.dumps(dict(id=name,session_seconds=session)))
    if posted:
        lock=a/'job01/post_once.lock';lock.write_text('x\n')
        t=time.time()-age;os.utime(lock,(t,t))
    if recovered:(a/'recovery_done.json').write_text('{}')
    return a


def main():
    tmp=Path(tempfile.mkdtemp(prefix='slot_gate_test_'))
    saved={n:getattr(G,n) for n in ('ROOT','EXPERIMENTS','SHARED','HERE')}
    held=[];out={}
    try:
        exp=tmp/'experiments';own=exp/'own_run';other=exp/'other_run';dead=exp/'dead_run'
        for d in (own,other,dead):(d/'live').mkdir(parents=True)
        G.ROOT=tmp;G.EXPERIMENTS=exp;G.SHARED=exp/'2026-12-06_api-429/shared_listing';G.HERE=own
        f=(other/'controller_rc.lock').open('a');fcntl.flock(f,fcntl.LOCK_EX);held.append(f)   # 別の実行dirの controller が動いている
        (dead/'controller_pd2.lock').write_text('')                                              # lock を握る controller がいない
        attempt(own,'c_0_01');attempt(other,'x_1_01',age=3*3600);attempt(other,'x_2_01')
        attempt(other,'x_3_01',recovered=True);attempt(other,'x_4_01',posted=False);attempt(other,'x_5_01',age=21600+3600+60)
        attempt(dead,'d_1_01');attempt(dead,'d_2_01')
        # (1)
        occ=G.local_occupied(G.alive_run_dirs(),time.time())
        assert sorted(o['attempt'] for o in occ)==['experiments/other_run/runs/x_1_01','experiments/other_run/runs/x_2_01','experiments/own_run/runs/c_0_01'],occ
        assert G.precheck(2)['decision']=='list'
        try:G.precheck(3);raise SystemExit('expected BlockingIOError')
        except BlockingIOError as e:assert str(e)=='skip_listing_locally_full'
        rec=json.loads((own/'live/slot_gate.json').read_text());assert rec['occupied']==3 and rec['need']==3 and rec['decision']=='skip_listing_locally_full'
        out['local_count']=dict(counted=3,excluded=['recovered','not_posted','past_session','dir_without_live_controller'])
        # (2)
        G.SHARED.mkdir(parents=True)
        G.note_429(http_error(429,'30'))
        b=json.loads((G.SHARED/'backoff.json').read_text());assert 115<b['not_before']-time.time()<=121,b
        try:G.precheck(1);raise SystemExit('expected BlockingIOError')
        except BlockingIOError as e:assert str(e)=='skip_listing_shared_429_backoff'
        (G.SHARED/'backoff.json').unlink();assert G.precheck(1)['decision']=='list'
        out['shared_429']='skip_listing_until_not_before'
        # (3)
        calls=[0];mode={'err':None}
        def fetch(kind,credential,dest):
            assert kind=='kernels';calls[0]+=1
            if mode['err']:raise mode['err']
            pages=[[dict(ref='o/k%d'%i) for i in range(100)],[dict(ref='o/last')],[]]
            rows=[]
            for k,chunk in enumerate(pages,1):
                (dest/f'kernels-page{k}.json').write_text(json.dumps(chunk));rows.extend(chunk)
            return rows
        r1=G.shared_kernel_listing('c',tmp/'s1',fetch);assert calls[0]==1 and len(r1)==101
        assert json.loads((tmp/'s1/shared_listing.json').read_text())['source']=='fetched'
        r2=G.shared_kernel_listing('c',tmp/'s2',fetch);assert calls[0]==1 and r2==r1
        assert json.loads((tmp/'s2/shared_listing.json').read_text())['source']=='shared_copy'
        assert sorted(p.name for p in (tmp/'s2').glob('kernels-page*.json'))==['kernels-page1.json','kernels-page2.json','kernels-page3.json']
        time.sleep(1.1);attempt(other,'x_6_01')   # 写しの後にPOSTがあった
        G.shared_kernel_listing('c',tmp/'s3',fetch);assert calls[0]==2
        G.shared_kernel_listing('c',tmp/'s4',fetch);assert calls[0]==2
        m=json.loads((G.SHARED/'meta.json').read_text());m['fetched_at']-=121;(G.SHARED/'meta.json').write_text(json.dumps(m))
        G.shared_kernel_listing('c',tmp/'s5',fetch);assert calls[0]==3
        m=json.loads((G.SHARED/'meta.json').read_text());m['fetched_at']-=121;(G.SHARED/'meta.json').write_text(json.dumps(m))
        mode['err']=http_error(500)
        try:G.shared_kernel_listing('c',tmp/'s6',fetch);raise SystemExit('expected HTTPError')
        except urllib.error.HTTPError:pass
        assert not (G.SHARED/'meta.json').exists() and not (G.SHARED/'backoff.json').exists()
        mode['err']=http_error(429)
        try:G.shared_kernel_listing('c',tmp/'s7',fetch);raise SystemExit('expected HTTPError')
        except urllib.error.HTTPError:pass
        assert (G.SHARED/'backoff.json').exists() and calls[0]==5
        (G.SHARED/'backoff.json').unlink();mode['err']=None
        out['shared_listing']=dict(fetches=5,copies=2,refetch_after=['post_once.lock','120s'],errors=['500 no backoff','429 backoff'])
        # (4) launch.post と platform_api.live_slots
        import launch as L,platform_api as P
        lsaved={n:getattr(L,n) for n in ('live_slots','others_waiting','token','RUNS')}
        psaved={n:getattr(P,n) for n in ('HERE','listing')}
        reached=[]
        class Reached(Exception):pass
        def fake_slots(credential,path):reached.append(path);raise Reached()
        try:
            L.live_slots=fake_slots;L.token=lambda:'c';L.RUNS=own/'runs';L.LISTING_FAILURES[0]=0
            job=dict(id='c_9',cards=[dict(card_id='c')],requires=[],session_seconds=1,all_raw_cap_bytes=1)
            L.others_waiting=lambda:['a','b']   # 要る枠3：3＋3＞5
            try:post_without_release(L,job);raise SystemExit('expected BlockingIOError')
            except BlockingIOError as e:assert str(e)=='skip_listing_locally_full'
            assert not reached and L.LISTING_FAILURES[0]==0 and not (own/'runs/c_9_01').exists()
            L.others_waiting=lambda:[]
            try:post_without_release(L,job);raise SystemExit('expected Reached')
            except Reached:pass
            assert len(reached)==1 and L.LISTING_FAILURES[0]==0 and not (own/'runs/c_9_01').exists()
            out['launch_post']='skip_before_listing_without_counting_a_failure; reaches live_slots when locally free'
            got=[]
            def fake_listing(kind,credential,dest):got.append(kind);return []
            P.HERE=tmp/'p_here';(tmp/'p_here').mkdir();P.listing=fake_listing
            rows,active=P.live_slots('c',tmp/'p_snap')
            assert got==['kernels'] and json.loads((tmp/'p_snap/shared_listing.json').read_text())['source']=='fetched'
            rows,active=P.live_slots('c',tmp/'p_snap2')
            assert got==['kernels'] and json.loads((tmp/'p_snap2/shared_listing.json').read_text())['source']=='shared_copy'
            out['platform_live_slots']='uses shared_kernel_listing'
        finally:
            for n,v in lsaved.items():setattr(L,n,v)
            for n,v in psaved.items():setattr(P,n,v)
    finally:
        for n,v in saved.items():setattr(G,n,v)
        for f in held:f.close()
        shutil.rmtree(tmp)
    res=dict(status='passed',checks=out,slot_gate_sha256=sha(HERE/'slot_gate.py'),launch_sha256=sha(HERE/'launch.py'),platform_api_sha256=sha(HERE/'platform_api.py'),
             test_sha256=sha(HERE/'test_slot_gate.py'),posts=0,network_calls=0)
    save(HERE/'slot_gate_checks.json',res);print(json.dumps(res,ensure_ascii=False))


def post_without_release(L,job):
    """launch.post を、release.json の照合・期限・空き容量・requires の確認だけ通して呼ぶ（それらは凍結前のこの検査の対象外）。"""
    real_read=L.read
    def read(p):
        p=Path(p)
        if p.name=='release.json':return dict(files_sha256={})
        if p.name=='plan.json':return dict(jobs=[job])
        if p.name=='clock.json':return dict(deadline_utc='2099-01-01T00:00:00+00:00')
        return real_read(p)
    L.read=read
    try:return L.post(job,1)
    finally:L.read=real_read


if __name__=='__main__':main()
