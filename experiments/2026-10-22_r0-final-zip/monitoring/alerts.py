"""既存30秒監視の新しい接続エラー・無応答だけをモデルへ返す。通信しない。"""
import json
from datetime import datetime,timezone
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]

def active_errors(watch,now):
    result={}
    checked=watch.get('checked_utc')
    # connection_noteは復旧後も残る履歴。最新GETが成功している間は再通知しない。
    age=(now-datetime.fromisoformat(checked)).total_seconds() if checked else float('inf')
    if watch.get('status','watching')=='watching' and watch.get('connection_error_active') and watch.get('connection_note'):
        result['connection_note']=watch['connection_note']
    if watch.get('retry_required'):result['retry_required']=True
    return result

def new_log_errors(data,offset):
    start=offset if offset<=len(data) else 0
    lines=data[start:].decode('utf-8',errors='replace').splitlines()
    return [line for line in lines if 'Error:' in line],len(data)

def main():
    state=json.loads((HERE/'state.json').read_bytes());path=HERE/'monitoring/active_seen.json'
    previous=json.loads(path.read_bytes()) if path.exists() else {};current={};found=[]
    offsets_path=HERE/'monitoring/log_offsets.json'
    offsets=json.loads(offsets_path.read_bytes()) if offsets_path.exists() else {}
    for name in state.get('active_attempts',[]):
        p=HERE/name/'watch_state.json'
        if not p.exists():continue
        watch=json.loads(p.read_bytes())
        log=p.parent/'watch.log'
        if log.exists():
            data=log.read_bytes();errors,offsets[name]=new_log_errors(data,offsets.get(name,len(data)))
            found.extend([name,'new_log_error',line] for line in errors)
        for key,value in active_errors(watch,datetime.now(timezone.utc)).items():
            identity=name+'|'+key;current[identity]=value
            if previous.get(identity)!=value:found.append([name,key,value])
    # 復旧時にactiveを落とし、同じ文言の次の障害も新規通知する。
    path.write_text(json.dumps(current,ensure_ascii=False)+'\n')
    offsets_path.write_text(json.dumps(offsets,ensure_ascii=False)+'\n')
    rate_path=HERE/'api_rate.json';seen=HERE/'monitoring/api_rate_seen.json'
    if rate_path.exists():
        rate=json.loads(rate_path.read_bytes());old=json.loads(seen.read_bytes()) if seen.exists() else {}
        if rate.get('http429_count',0)>old.get('http429_count',0):found.append(['shared_http429',rate.get('retry_not_before_utc'),rate.get('http429_count')])
        seen.write_text(json.dumps(rate,ensure_ascii=False)+'\n')
    if found:print(json.dumps(found,ensure_ascii=False))

if __name__=='__main__':main()
