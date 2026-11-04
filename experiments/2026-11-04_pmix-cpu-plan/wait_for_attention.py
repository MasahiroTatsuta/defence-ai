"""モデル向けイベント待ち。段階完了や定期heartbeatは通知せず、完了/要対応だけで終了。"""
import hashlib,json,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
SEEN=HERE/'model_notifications.json'
seen=set(json.loads(SEEN.read_bytes())) if SEEN.exists() else set()
def read(p):return json.loads(p.read_bytes())
def notify(kind,data):
    body=dict(kind=kind,data=data);key=hashlib.sha256(json.dumps(body,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    if key in seen:return False
    seen.add(key);temp=SEEN.with_suffix('.saving');temp.write_text(json.dumps(sorted(seen),indent=2)+'\n');temp.replace(SEEN)
    print(json.dumps(body,ensure_ascii=False),flush=True);return True
while True:
    path=HERE/'supervisor_state.json'
    if path.exists():
        s=read(path)
        if s['status']=='attention_required' and notify('attention_required',dict(status=s['status'],reason=s.get('reason'))):break
        if s['status'] in ('selected_R0_zip_ready','selected_Pmix_zip_ready'):
            notify('whole_pipeline_complete',read(HERE/'zip_readiness.json'));break
    alerted=False
    for phase in ('resource','exploration','confirmation'):
        p=ROOT/'experiments'/('2026-11-04_pmix-cpu-'+phase)/'state.json'
        if p.exists():
            s=read(p)
            if s.get('errors') and notify('cpu_attention_required',dict(phase=phase,errors=s['errors'])):alerted=True;break
    if alerted:break
    live=ROOT/'experiments/2026-11-02_pmix-live-backend'
    pending_main=[] if (live/'main_completion.json').exists() else list((live/'runs').glob('main_*/retry_action.json'))
    for p in pending_main:
        if read(p.parent/'job01/execution.json').get('kind')!='main':continue
        r=read(p)
        if r.get('status')=='budget_or_slot_prevents_retry' and notify('main_retry_needs_attention',dict(attempt=p.parent.name,status=r['status'],reason=r.get('reason'))):alerted=True;break
    if alerted:break
    time.sleep(30)
