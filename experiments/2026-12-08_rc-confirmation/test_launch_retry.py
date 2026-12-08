"""（RC追試：PD2C の検査の写し）PD2 で launch.py に足した「入力の確認の通信の失敗は、POSTしていない attempt dir を live/ へ移して次の周回にやり直す」の手元検査。新しい対戦0、POST0、通信0。
この実行dirの launch.py（凍結するbytesそのもの）を読み込み、モジュールの HERE・RUNS を一時dirへ差し替え、通信の関数・Notebook の組立て・git を偽物に替えて
post() を呼ぶ（この実行dirの runs/・live/ には書かない）。
(1) データセットの状態の確認が HTTPError(429)：BlockingIOError。attempt dir は live/unposted_<attempt>_<UTC>/ へ移り（中身は残る）、runs/ には残らない。
    live/input_retry.json の consecutive が1ずつ増える。freezeコミット（git）・post_once.lock・POST は行わない。空き枠の確認の数え方（LISTING_FAILURES）は0のまま。
(2) 同じ失敗が20回続くと、20回目は移したうえで元の HTTPError をそのまま上げる（controller は止まる）。
(3) データセットの一覧の ValueError（一覧の不完全）も (1) と同じ。kernel の入力の確認（input_status）の HTTPError も (1) と同じ。
(4) 入力が ready でない（AssertionError）は、これまでどおりそのまま上げ、attempt dir は runs/ に残す（移さない）。
(5) 空き枠の確認（live_slots）の失敗は、これまでどおり attempt dir を作る前に BlockingIOError（LISTING_FAILURES・live/listing_retry.json）。
(6) 入力の確認が3回失敗した後に通ると、INPUT_FAILURES は0に戻り、freezeコミット（git）まで進む（偽の git が止める）。
出力 launch_retry_checks.json。"""
import json,shutil,sys,tempfile,urllib.error
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import launch as L
from common import save,sha


class StopAtGit(Exception):pass


def main():
    assert Path(L.__file__).resolve().parent==HERE
    real_here,real_runs=L.HERE,L.RUNS
    tmp=Path(tempfile.mkdtemp(prefix='pd2_launch_test_'))
    job=dict(id='exploration_0',cards=[dict(card_id='c')],requires=[],session_seconds=1,all_raw_cap_bytes=1)
    (tmp/'clock.json').write_text(json.dumps(dict(deadline_utc='2099-01-01T00:00:00+00:00')))
    (tmp/'plan.json').write_text(json.dumps(dict(jobs=[job])))
    (tmp/'release.json').write_text(json.dumps(dict(files_sha256={})))
    calls=dict(git=0,get=0,listing=0,slots=0,input_status=0)
    mode=dict(get='http',listing='ok',slots='ok',kernel='ok',kernel_inputs=[])
    def fake_slots(credential,path):
        calls['slots']+=1
        if mode['slots']=='http':raise urllib.error.HTTPError('https://x/kernels/list',429,'Too Many Requests',{},None)
        path.mkdir(parents=True);(path/'kernels-page1.json').write_text('[]');return [],[]
    def fake_get(url,credential):
        calls['get']+=1
        if '/kernels/pull' in url:return dict(metadata=dict(currentVersionNumber=1,isPrivate=True))
        if mode['get']=='http':raise urllib.error.HTTPError(url,429,'Too Many Requests',{},None)
        if mode['get']=='not_ready':return dict(status='pending')
        return dict(status='ready')
    def fake_listing(kind,credential,path):
        calls['listing']+=1
        if mode['listing']=='incomplete':raise ValueError('incomplete listing')
        return [dict(ref='o/ds',isPrivate=True,currentVersionNumber=1)]
    def fake_input_status(spec,ref,credential,folder):
        calls['input_status']+=1
        if mode['kernel']=='http':raise urllib.error.HTTPError('https://x/kernels/status',429,'Too Many Requests',{},None)
    def fake_notebook(j,attempt):
        attempt.mkdir(parents=True);(attempt/'notebook.ipynb').write_text('{}');(attempt/'spec.json').write_text('{}')
        return dict(dataset_inputs=['o/ds'],kernel_inputs=list(mode['kernel_inputs']),docker_image='img')
    def fake_git(*args):calls['git']+=1;raise StopAtGit('stopped at the freeze commit')
    saved={n:getattr(L,n) for n in ('HERE','ROOT','RUNS','token','live_slots','get','listing','input_status','others_waiting','git')}
    saved_notebook=L.build.notebook
    saved_precheck=L.slot_gate.precheck   # 追試（12/08）：slot_gate の手元の数え（本物の実行dirを読む）は test_slot_gate.py で検査する。ここでは常に一覧へ進ませる
    L.slot_gate.precheck=lambda need:dict(decision='list',need=need)
    L.HERE=tmp;L.ROOT=tmp;L.RUNS=tmp/'runs';L.token=lambda:'credential';L.live_slots=fake_slots;L.get=fake_get;L.listing=fake_listing;L.input_status=fake_input_status
    L.others_waiting=lambda:[];L.git=fake_git;L.build.notebook=fake_notebook
    L.LISTING_FAILURES[0]=0;L.INPUT_FAILURES[0]=0
    attempt=tmp/'runs'/'exploration_0_01'
    def aside():return sorted((tmp/'live').glob('unposted_exploration_0_01_*'))
    def retry():return json.loads((tmp/'live'/'input_retry.json').read_text())
    out={}
    try:
        # (1) 429 on the dataset status check, 19 times
        for k in range(1,20):
            try:L.post(job,1);raise SystemExit('expected BlockingIOError')
            except BlockingIOError:pass
            a=aside();assert not attempt.exists() and len(a)==k,(k,a)
            assert (a[-1]/'job.json').exists() and (a[-1]/'job01'/'slot_policy.json').exists() and (a[-1]/'job01'/'slots'/'kernels-page1.json').exists()
            assert not any((a[-1]/'job01'/n).exists() for n in ('post_once.lock','execution.json','request.json','post.json'))
            r=retry();assert r['consecutive']==k and r['limit']==20 and r['stage'].startswith('input check') and r['last']['error_type']=='HTTPError',r
            assert L.LISTING_FAILURES[0]==0 and not (tmp/'live'/'listing_retry.json').exists()
        out['http_429_retries']=19
        # (2) the 20th consecutive failure re-raises the HTTPError after moving the attempt aside
        try:L.post(job,1);raise SystemExit('expected HTTPError')
        except urllib.error.HTTPError:pass
        assert retry()['consecutive']==20 and not attempt.exists() and len(aside())==20
        out['http_429_20th']='raised_after_moving_aside'
        # (3) incomplete dataset listing and a kernel input status failure are handled the same way
        L.INPUT_FAILURES[0]=0;mode.update(get='ok',listing='incomplete')
        try:L.post(job,1);raise SystemExit('expected BlockingIOError')
        except BlockingIOError:pass
        assert retry()['last']['error_type']=='ValueError' and retry()['consecutive']==1 and not attempt.exists() and len(aside())==21
        mode.update(listing='ok',kernel='http',kernel_inputs=['o/kernel'])
        try:L.post(job,1);raise SystemExit('expected BlockingIOError')
        except BlockingIOError:pass
        assert retry()['last']['error_type']=='HTTPError' and retry()['consecutive']==2 and not attempt.exists() and len(aside())==22
        out['incomplete_listing_and_kernel_status']='moved_aside_and_retried'
        # (4) an input that is not ready (AssertionError) still stops, and the attempt dir stays in runs/
        L.INPUT_FAILURES[0]=0;mode.update(get='not_ready',kernel='ok',kernel_inputs=[])
        try:L.post(job,1);raise SystemExit('expected AssertionError')
        except AssertionError:pass
        assert (attempt/'job.json').exists() and len(aside())==22 and L.INPUT_FAILURES[0]==0
        out['not_ready']='raised_and_kept_in_runs'
        shutil.rmtree(attempt)
        # (5) the slot listing failure is unchanged: BlockingIOError before any attempt dir, counted in LISTING_FAILURES
        mode.update(slots='http',get='ok')
        try:L.post(job,1);raise SystemExit('expected BlockingIOError')
        except BlockingIOError:pass
        assert not attempt.exists() and json.loads((tmp/'live'/'listing_retry.json').read_text())['consecutive']==1 and L.LISTING_FAILURES[0]==1 and len(aside())==22
        out['slot_listing']='unchanged'
        # (6) three input failures, then the input checks pass: the counter resets and post() reaches the freeze commit
        mode.update(slots='ok',get='http')
        for k in range(3):
            try:L.post(job,1);raise SystemExit('expected BlockingIOError')
            except BlockingIOError:pass
        assert L.INPUT_FAILURES[0]==3 and L.LISTING_FAILURES[0]==0
        mode.update(get='ok')
        try:L.post(job,1);raise SystemExit('expected StopAtGit')
        except StopAtGit:pass
        assert L.INPUT_FAILURES[0]==0 and calls['git']==1 and (attempt/'job01'/'execution.json').exists() and not (attempt/'job01'/'post_once.lock').exists()
        assert json.loads((attempt/'job01'/'execution.json').read_text())['slug']==L.SLUG_PREFIX+'1'   # 探索 defence-ai-pdy1、追試 defence-ai-pdw1
        out['reset_after_success']='reached_the_freeze_commit'
    finally:
        for n,v in saved.items():setattr(L,n,v)
        L.build.notebook=saved_notebook
        L.slot_gate.precheck=saved_precheck
        shutil.rmtree(tmp)
    assert L.HERE==real_here==HERE and L.RUNS==real_runs and L.ROOT==HERE.parents[1]
    res=dict(status='passed',checks=out,calls=calls,launch_sha256=sha(HERE/'launch.py'),test_sha256=sha(HERE/'test_launch_retry.py'),posts=0,network_calls=0)
    save(HERE/'launch_retry_checks.json',res);print(json.dumps(res,ensure_ascii=False))


if __name__=='__main__':main()
