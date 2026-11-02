"""別GPU並列の主条件を照合する予備ゲート。単独ではreleaseしない。"""
def verify(a,b,source_sha):
    if set(a)!=set(b):raise ValueError('pair evidence schema mismatch')
    for item in (a,b):
        if item.get('native') is not True or item.get('api_all_recovered') is not True or item.get('independent_audit') is not True:raise ValueError('unverified pair')
        if item.get('source_sha256')!=source_sha or item.get('gpu_model')!='Tesla T4':raise ValueError('source or GPU model mismatch')
        if not isinstance(item.get('gpu_uuid'),str) or item['gpu_uuid'] in ('','None'):raise ValueError('GPU UUID missing')
        if item.get('teacher')!='Ctrain' or item.get('completed_matches')!=4 or type(item.get('updates')) is not int or item['updates']<32:raise ValueError('training smoke incomplete')
        if item.get('fixed_batch_checked') is not True or item.get('replay_opponent_count')!=0:raise ValueError('fixed batch or replay check missing')
    if {a.get('arm'),b.get('arm')}!={'Ctrain','Pmix'}:raise ValueError('wrong arms')
    if a['seeds']!=b['seeds'] or a['scenario_sha256']!=b['scenario_sha256'] or a['initial_physics_sha256']!=b['initial_physics_sha256']:raise ValueError('paired scenario differs')
    return {'status':'structural_pair_check_only','different_gpu_uuids':a['gpu_uuid']!=b['gpu_uuid'],'gpu_uuids':[a['gpu_uuid'],b['gpu_uuid']],'main_release':False}
