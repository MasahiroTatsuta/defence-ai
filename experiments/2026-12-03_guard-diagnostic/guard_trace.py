"""守りの診断（判断に使わない、新しい対戦0）：こちらの合法入力のtrace（s1_legal.jsonl.xz）から、相手の航跡がこちらの護衛へ近づいたときに、
こちらの戦闘機（とくに守り役）がどこに・どの高さに・何発持っていて、その航跡を狙って撃ったかを試合ごとに数える。

座標は自チーム座標（こちらの陣は x<0、z は下向きなので高度は −z）。護衛との距離は水平距離。
- 脅威：こちらの護衛から水平 THREAT_KM 以内の相手の航跡（相手護衛は自陣から出ないので入らない）。
- T60・T40・T20：脅威が初めて護衛の 60・40・20 km 以内に入った時刻（全機の航跡の和で判定）。
- 守り役：L1の規則の守り役（decision['l1']['guard']）。L1の規則が無い腕では記録なし。
- 発射：記録の launch_flag（R0の発射指令）。狙った航跡は、その行の applied_action の target（0は撃たない、k は航跡一覧の k−1 番）。
結果・終了時刻・終了理由は 0/validation_results.json（公式の集計）。"""
import json,lzma,math,statistics as st,sys
from pathlib import Path

THREAT_KM=60.0


def h(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def d3(a,b):return math.dist(a,b)
def alt(p):return -p[2]


def load(dest):
    dest=Path(dest)
    card=json.loads((dest/'card.json').read_text())
    vr,=json.loads((dest/'0/validation_results.json').read_text())['details'].values()
    own=card['color'];score=float(vr['scores'][own])
    res='Draw' if score==.5 else 'Win' if score>.5 else 'Lose'
    rows=[json.loads(l) for l in lzma.open(dest/'s1_legal.jsonl.xz')]
    rows=[r for r in rows if r['kind']=='deploy' and 'input' in r]
    return card,dict(score=score,result=res,end_time=float(vr['diagnostics']['spent_time']),end_reason=vr['endReason']),rows


def match(dest):
    card,out,rows=load(dest)
    by_t={}
    for r in rows:by_t.setdefault(r['input']['t'],[]).append(r)
    first={};at60=None;guards={}
    shots=dict(guard_at_threat=0,others_at_threat=0,guard_other=0,others_other=0)
    assigned_rows=0;guard_assigned_rows=0;guard_rows_after60=0;guard_alt_after60=[];guard_dist_to_threat_after60=[]
    for t in sorted(by_t):
        recs=by_t[t];esc=recs[0]['input']['escort']['p']
        tracks={}
        for r in recs:
            for p,v in r['input']['enemies']:tracks[(round(p[0],-2),round(p[1],-2),round(p[2],-2))]=(p,v)
        threats=[(p,v) for p,v in tracks.values() if h(p,esc)<=THREAT_KM*1000]
        dmin=min((h(p,esc) for p,v in tracks.values()),default=math.inf)
        for km in (60,40,20):
            if km not in first and dmin<=km*1000:first[km]=t
        g=next((r['decision']['l1']['guard'] for r in recs if isinstance(r['decision'].get('l1'),dict) and r['decision']['l1'].get('guard')),None)
        if g:guards[g]=guards.get(g,0)+1
        friends={f['name']:f for r in recs for f in r['input']['friends']}
        if 60 in first and at60 is None:
            tp,tv=min(threats,key=lambda c:h(c[0],esc))
            near=min(friends.values(),key=lambda f:d3(f['p'],tp))
            gf=friends.get(g) if g else None
            at60=dict(t=t,threat_alt_m=alt(tp),threat_speed_mps=math.hypot(*tv[:2]),threat_x_km=tp[0]/1000,escort_x_km=esc[0]/1000,
                      nearest_own=dict(is_guard=(near['name']==g),dist_to_threat_km=d3(near['p'],tp)/1000,alt_m=alt(near['p']),ammo=near['ammo'],dist_to_escort_km=h(near['p'],esc)/1000),
                      guard=None if gf is None else dict(dist_to_threat_km=d3(gf['p'],tp)/1000,horizontal_to_threat_km=h(gf['p'],tp)/1000,alt_m=alt(gf['p']),ammo=gf['ammo'],dist_to_escort_km=h(gf['p'],esc)/1000),
                      own_alive=len(friends),own_armed=sum(f['ammo']>0 for f in friends.values()))
        for r in recs:
            me=r['input']['own'];en=r['input']['enemies'];k=int(r['applied_action']['target'])
            tgt=en[k-1] if 1<=k<=len(en) else None
            at_threat=tgt is not None and h(tgt[0],esc)<=THREAT_KM*1000
            p1=r['decision'].get('p1') or {}
            if p1.get('applied') and p1.get('track_index') is not None:
                assigned_rows+=1;guard_assigned_rows+=(me==g)
            if me==g and 60 in first:
                guard_rows_after60+=1;guard_alt_after60.append(alt(friends[me]['p']) if me in friends else math.nan)
                if threats:guard_dist_to_threat_after60.append(min(d3(friends[me]['p'],p) for p,v in threats)/1000)
            if r.get('launch_flag'):
                key=('guard' if me==g else 'others')+('_at_threat' if at_threat else '_other')
                shots[key]+=1
    out.update(card=dict(arm=card['variant'],opponent=card['opponent'],color=card['color'],unit=card['unit']),first_within_s=first,at60=at60,
               guard_main=max(guards,key=guards.get) if guards else None,guard_changes=len(guards),launches=shots,
               p1_assigned_rows=assigned_rows,guard_p1_assigned_rows=guard_assigned_rows,
               guard_alt_after60_median=(st.median([x for x in guard_alt_after60 if math.isfinite(x)]) if guard_alt_after60 else None),
               guard_min_dist_to_threat_after60_km=(min(guard_dist_to_threat_after60) if guard_dist_to_threat_after60 else None))
    return out


def med(x):
    x=[v for v in x if v is not None and math.isfinite(v)]
    return round(st.median(x),1) if x else None


def summarize(ms):
    lost=[m for m in ms if m['result']=='Lose' and m['end_reason']=='ELIMINATION']
    a60=[m['at60'] for m in ms if m['at60']]
    return dict(n=len(ms),win=sum(m['result']=='Win' for m in ms),lose=sum(m['result']=='Lose' for m in ms),
                escort_lost_median_s=med([m['end_time'] for m in lost]),
                T60_median_s=med([m['first_within_s'].get(60) for m in ms]),T20_median_s=med([m['first_within_s'].get(20) for m in ms]),
                lost_after_T60_median_s=med([m['end_time']-m['first_within_s'][60] for m in lost if 60 in m['first_within_s']]),
                threat_alt_at60_median_m=med([a['threat_alt_m'] for a in a60]),
                nearest_own_dist_at60_km=med([a['nearest_own']['dist_to_threat_km'] for a in a60]),nearest_own_alt_at60_m=med([a['nearest_own']['alt_m'] for a in a60]),
                nearest_is_guard=sum(bool(a['nearest_own']['is_guard']) for a in a60),
                guard_dist_at60_km=med([a['guard']['dist_to_threat_km'] for a in a60 if a['guard']]),guard_alt_at60_m=med([a['guard']['alt_m'] for a in a60 if a['guard']]),
                guard_ammo_at60=med([a['guard']['ammo'] for a in a60 if a['guard']]),guard_to_escort_at60_km=med([a['guard']['dist_to_escort_km'] for a in a60 if a['guard']]),
                guard_alt_after60_median_m=med([m['guard_alt_after60_median'] for m in ms]),guard_min_dist_after60_km=med([m['guard_min_dist_to_threat_after60_km'] for m in ms]),
                launches_at_threat_per_match=dict(guard=st.fmean(m['launches']['guard_at_threat'] for m in ms),others=st.fmean(m['launches']['others_at_threat'] for m in ms)),
                launches_other_per_match=dict(guard=st.fmean(m['launches']['guard_other'] for m in ms),others=st.fmean(m['launches']['others_other'] for m in ms)),
                guard_p1_assigned_rows_per_match=st.fmean(m['guard_p1_assigned_rows'] for m in ms))


def match_dirs(run_dirs):
    for rd in run_dirs:
        for m in sorted(Path(rd).glob('runs/*/job01/recovered/files/*/matches/*')):
            if (m/'s1_legal.jsonl.xz').exists() and (m/'0/validation_results.json').exists():yield m


if __name__=='__main__':
    ms=[match(d) for d in match_dirs(sys.argv[1:])]
    groups={}
    for m in ms:
        for k in (f"{m['card']['arm']}|{m['card']['opponent']}",f"{m['card']['arm']}|all"):groups.setdefault(k,[]).append(m)
    out=dict(matches=len(ms),groups={k:summarize(v) for k,v in sorted(groups.items())})
    print(json.dumps(out,ensure_ascii=False,indent=1))
