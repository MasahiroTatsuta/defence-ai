"""W1の各試合で、突破役の運命（撃墜・弾切れ・到達）と勝敗を並べる（判定後の診断、新対戦0）。
自軍機の死亡時刻＝その機体が味方一覧（合法観測、生存機のみ）に最後に現れた時刻。到達＝突破役が相手護衛の予測点まで40km以内。"""
import sys,math,json,statistics as st
from collections import defaultdict,Counter
sys.path.insert(0,'diag')
from load import matches,rows,result

def analyse(card,ch,p):
    rs=rows(p);v=result(p);own=card['color'];score=ch['scores'][own];end=v['diagnostics']['spent_time']
    last={};first_striker=None;chain=[];reach={};evade=defaultdict(list);ammo={};pos={};near_enemy={};near_friend={};tdist={};esc_lost=None
    for r in rs:
        s=r['input'];t=s['t'];d=r['decision'];me=next((f for f in s['friends'] if f['name']==s['own']),None)
        for f in s['friends']:last[f['name']]=max(last.get(f['name'],-1),t);ammo[f['name']]=f['ammo']
        st_=d.get('strikers')
        if st_:
            if first_striker is None:first_striker=st_[0]
            if not chain or chain[-1][1]!=st_[0]:chain.append((t,st_[0]))
        if d['mode']=='R0_INVALID' and 'escort' in str(d.get('reason','')) and esc_lost is None:esc_lost=t
        if st_ and me and s['own']==st_[0]:
            n=s['own'];pos[n]=(t,me['p'],me['ammo'])
            if d['mode']=='R0_EVADE':evade[n].append(t)
            if d.get('target'):
                dd=math.hypot(d['target'][0]-me['p'][0],d['target'][1]-me['p'][1]);tdist[n]=dd
                if dd<40000 and n not in reach:reach[n]=t
            en=[math.hypot(e[0][0]-me['p'][0],e[0][1]-me['p'][1]) for e in s['enemies']]
            near_enemy[n]=(min(en) if en else None,sum(x<40000 for x in en))
            fr=[math.hypot(f['p'][0]-me['p'][0],f['p'][1]-me['p'][1]) for f in s['friends'] if f['name']!=n]
            near_friend[n]=min(fr) if fr else None
    outcome='win' if score>.5 else 'loss' if score<.5 else 'draw'
    fates=[]
    for i,(t0,n) in enumerate(chain):
        died=last.get(n,-1)<end-3.5
        nxt=chain[i+1][0] if i+1<len(chain) else None
        fate='reached' if n in reach else ('killed' if died and (nxt is None or last[n]<nxt+3.5) else 'ammo_out' if nxt is not None else 'alive_at_end')
        tl,pp,am=pos.get(n,(None,None,None))
        fates.append(dict(name=n,start=t0,fate=fate,died=died,death_t=last.get(n) if died else None,reach_t=reach.get(n),x_km=None if pp is None else pp[0]/1000,
            dist_to_target_km=None if n not in tdist else tdist[n]/1000,ammo_last=am,evade_rows_last60=sum(1 for x in evade[n] if last.get(n,0)-60<=x),evade_rows=len(evade[n]),
            nearest_enemy_km=None if near_enemy.get(n,(None,))[0] is None else near_enemy[n][0]/1000,enemies_within40=near_enemy.get(n,(None,0))[1],nearest_friend_km=None if near_friend.get(n) is None else near_friend[n]/1000))
    return dict(card=card['card_id'],block=card['block'],opponent=card['opponent'],color=own,outcome=outcome,score=score,end=end,endReason=v['endReason'],numAlives=v['numAlives'],
        fates=fates,any_reach=any(f['fate']=='reached' for f in fates),first_fate=fates[0]['fate'] if fates else None,escort_lost_t=esc_lost,
        own_alive=v['numAlives'][own],opp_alive=v['numAlives']['Blue' if own=='Red' else 'Red'])

if __name__=='__main__':
    out=[analyse(*m) for m in matches('W1')]
    json.dump(out,open('diag/striker_fate.json','w'))
    g=defaultdict(Counter)
    for o in out:
        key=(o['block']+'/'+o['opponent'],o['outcome'])
        g[key]['n']+=1;g[key]['reach']+=o['any_reach'];g[key]['first_'+str(o['first_fate'])]+=1
    for k in sorted(g):print(k,dict(g[k]))
