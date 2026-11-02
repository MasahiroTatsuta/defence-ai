"""30秒スクリプト用の試行監視接続。実API backend未実装につきCLIは起動拒否。"""
import time
TERMINAL={'complete','error','cancelAcknowledged'}

def cycle(backend,now):
    """backendは永続state・SSE進捗・原本保全・予約付POST・全回収を実装する。"""
    attempts=list(backend.list_attempts())
    if not attempts:return {'status':'no_attempt','notify':False}
    problems=[]
    for a in attempts:
        if a.get('all_api_recovered'):continue
        state=backend.poll(a)
        # pollingのsuccessful/runningだけではlast_progressを更新しない。
        status=state['remote_status']
        if status in TERMINAL:
            backend.recover_all(a,status)
            continue
        last=state.get('last_saved_progress_monotonic')
        if last is None:last=a['post_monotonic']
        if now<last:raise ValueError('nonmonotonic real progress')
        if now-last<300 or a.get('retry_dispatched') or a.get('retry_blocked'):continue
        # 旧版の実行停止は待たず、旧版もwatch/recover対象に残す。
        backend.preserve_snapshot_and_post_lock(a)
        try:
            backend.reserve_and_repost_same_conditions(a)
        except backend.BudgetOrSlotUnavailable as e:
            backend.record_retry_blocked(a,str(e));problems.append(str(e))
    refreshed=list(backend.list_attempts())
    if refreshed and all(a.get('remote_status') in TERMINAL and a.get('all_api_recovered') for a in refreshed):
        return {'status':'all_terminal_and_recovered','notify':True}
    if problems:return {'status':'attention_required','notify':True,'reasons':problems}
    return {'status':'monitoring','notify':False}

def run(backend):
    while True:
        result=cycle(backend,time.monotonic())
        if result['notify']:
            backend.notify_once(result)
            if result['status']=='all_terminal_and_recovered':return
        time.sleep(30)

if __name__=='__main__':raise RuntimeError('PREPARATION ONLY: real API/SSE/recovery backend and budget gate are not connected')
