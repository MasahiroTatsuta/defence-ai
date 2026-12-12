import hashlib,json,re,time,sys,urllib.parse,urllib.request
from pathlib import Path
from urllib.error import HTTPError
from common import HERE,ROOT,OWNER,read,save,stamp
from transport import API,get,token,fetch_files
POLICY_ROOT=ROOT/'experiments/2026-11-02_pmix-live-backend'
sys.path.append(str(POLICY_ROOT))
TERMINAL={"complete","error","cancelAcknowledged"}

def query(slug):return urllib.parse.urlencode(dict(userName=OWNER,kernelSlug=slug))

def listing(kind,credential,dest):
    rows=[]
    for page in range(1,21):
        opts=dict(group='profile',user=OWNER,page=page,pageSize=100) if kind=='kernels' else dict(group='my',page=page)
        chunk=get(API+'/'+kind+'/list?'+urllib.parse.urlencode(opts),credential)
        if not isinstance(chunk,list):raise ValueError('owner pagination invalid')
        save(dest/f'{kind}-page{page}.json',chunk)
        if not chunk:return rows
        rows.extend(chunk)
    raise ValueError('owner listing incomplete')

def live_slots(credential,dest,*,reserve_default_rows=False):
    import slot_gate  # 12/08：一覧は120秒の共有の写しを使い回し、429は全 controller で待つ（slot_gate.py）
    rows=slot_gate.shared_kernel_listing(credential,dest,listing);cachepath=HERE/'terminal_cache.json'
    from restart_policy import anonymous_idle,baseline_idle,policy
    receipt=policy(POLICY_ROOT)  # 旧POST原本のSHAは1つの一覧snapshotにつき1回検査。
    baseline_anonymous=anonymous_idle(rows,POLICY_ROOT,receipt=receipt)
    cache=read(cachepath) if cachepath.exists() else {};active=[];pending=[];observations=[];errors=[]
    for row in rows:
        # CPU Sourceの再試行では、識別不能な既定値行を空き枠と見なさず、
        # 1件につきCPU/GPUの両方を占有する最悪ケースとして予約する。
        if row.get('id')==0 and row.get('ref')=='' and row.get('slug')=='' and row.get('author')=='' and row.get('currentVersionNumber')==0:
            if baseline_anonymous:continue
            active.append(dict(ref='',status='unidentified',unknown_hardware=True));continue
        # ユーザーがNo Active Eventsを確認した同じ保存版/実行時刻の行。
        # 新ID、版更新、実行時刻変更はこの基準に含めない。
        if baseline_idle(row,POLICY_ROOT,receipt=receipt):continue
        key=row['ref']+'|'+str(row['currentVersionNumber'])+'|'+str(row.get('lastRunTime'))
        # 404は終端でなく、旧cacheに残っていても毎回事実を再確認する。
        if cache.get(key) not in TERMINAL:pending.append((key,row))
    def check(pair):
        key,row=pair
        try:status=get(API+'/kernels/status?'+query(row['ref'].split('/')[-1]),credential)
        except HTTPError as exc:
            status=dict(status='not_found' if exc.code==404 else 'connection_error',http_code=exc.code)
        except OSError as exc:status=dict(status='connection_error',reason=type(exc).__name__+': '+str(exc))
        return key,row,status
    for pair in pending:
        time.sleep(1.1)
        key,row,status=check(pair)
        observations.append(dict(ref=row['ref'],status=status))
        if status['status'] in TERMINAL:cache[key]=status['status']
        elif status['status']=='not_found':
            cache.pop(key,None)
            if baseline_idle(row,POLICY_ROOT,receipt=receipt):continue
            active.append(dict(ref=row['ref'],status='not_found',unknown_hardware=True))
        elif status['status']=='connection_error':
            errors.append(dict(ref=row['ref'],status=status));break
        else:active.append(dict(ref=row['ref'],status=status['status'],enableGpu=row['enableGpu']))
    from restart_policy import delegated_names
    for name in sorted(delegated_names(POLICY_ROOT)):
        state_path=POLICY_ROOT/'runs'/name/'watch_state.json';state=read(state_path) if state_path.exists() else {}
        if state.get('remote_status') in TERMINAL and state.get('all_api_recovered') is True:continue
        ref=OWNER+'/'+name.removeprefix('source_')
        if not any(x.get('ref')==ref for x in active):active.append(dict(ref=ref,status='unresolved_cpu_reservation',enableGpu=False,reserved_cpu_only=True))
    save(cachepath,cache);save(dest/'live_status_observations.json',observations);save(dest/'active_sessions.json',active)
    if errors:raise ConnectionError('live session verification failed: '+str(errors))
    return rows,active

def input_status(spec,ref,credential,snap):
    slug=ref.split('/')[-1]
    try:result=get(API+'/kernels/status?'+query(slug),credential)
    except HTTPError as exc:
        if exc.code!=404 or ref not in spec['archived_input_proofs']:raise
        # Saved v1 Inputs can remain available while live-session status returns 404.
        # Check current saved output manifests against exact retained-original hashes.
        files,_=fetch_files(OWNER,slug,credential)
        checked=[]
        for pin in spec['archived_input_proofs'][ref]:
            candidates=[r for r in files if ((r.get('fileName') or r.get('fileNameNullable',''))==pin['file_name'] if 'file_name' in pin else (r.get('fileName') or r.get('fileNameNullable','')).endswith(pin['suffix']))]
            if len(candidates)!=1:raise ValueError('archived saved output manifest missing/ambiguous')
            entry,=candidates
            with urllib.request.urlopen(entry.get('url') or entry['urlNullable'],timeout=60) as response:data=response.read(4*1024**2+1)
            if len(data)>4*1024**2 or hashlib.sha256(data).hexdigest()!=pin['sha256'] or ('bytes' in pin and len(data)!=pin['bytes']):
                raise ValueError('archived saved Input manifest SHA differs')
            name=entry.get('fileName') or entry['fileNameNullable'];(snap/(slug+'_'+Path(name).name)).write_bytes(data)
            checked.append(dict(file_name=name,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data)))
        save(snap/(slug+'_output-list.json'),[{k:v for k,v in r.items() if 'url' not in k.lower()} for r in files])
        result=dict(status='archived_saved_output_verified',live_status_http_code=404,version=1,
            verified_files=checked,live_session_not_found=True,
            meaning='saved output proof, not an API complete status; full bundle SHA verified again on Kaggle')
    save(snap/(slug+'-status.json'),result)
    if result['status'] not in ('complete','archived_saved_output_verified'):raise ValueError('Input not terminal/verified saved output')
    return result
