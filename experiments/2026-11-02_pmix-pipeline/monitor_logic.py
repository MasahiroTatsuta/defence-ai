"""イベント監視の純粋な判断。API通信・POST・保存は呼出元の責任。"""
TERMINAL={'complete','error','cancelAcknowledged'}

def decide(state,now):
    """時刻は単調秒。running/API成功はprogressと見なさない。"""
    if not isinstance(state,dict) or not isinstance(now,(int,float)):raise ValueError('bad state')
    if state.get('remote_status') in TERMINAL:
        return 'recover_all' if not state.get('all_api_recovered') else 'inspect'
    if state.get('retry_dispatched'):return 'watch_original_and_retry'
    t=state.get('last_real_progress_monotonic',state.get('post_monotonic'))
    if type(t) not in (int,float) or now<t:raise ValueError('invalid progress clock')
    if now-t<300:return 'watch'
    if state.get('budget_reserved') is not True or state.get('slot_available') is not True:
        return 'retain_and_escalate_budget_or_slot'
    if state.get('old_raw_and_lock_preserved') is not True:
        return 'preserve_before_retry'
    return 'repost_same_conditions_and_keep_original_watch'

def all_recovered(attempts):
    if not attempts:return False
    return all(a.get('remote_status') in TERMINAL and a.get('all_api_recovered') is True for a in attempts)
