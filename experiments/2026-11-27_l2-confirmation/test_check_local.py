"""Notebook内の検査（helpers/s1_check.py → l2_verify.check_match → q1_verify.check_match(·,'Q1') → …）を、Q1探索で実際に記録されたQ1の試合（Gブロック）で手元実行する。
(1) Q1の記録をそのまま土台Q1として検査 → 合格（L1・L2の記録0）
(2) 同じ記録をL2の形へ変換（630秒より前の行は l2_reference.keep()、以降の行は合法入力に l1_reference.decide を当て、差し替えの行は記録した基底で機体基準へ変換して turn を選び、
    deployの記録 last_action_obs・dstDir もその turn の方位に揃える）→ 合格、l1_applied が一致
(3) 違反：L2の記録をQ1として検査・630秒より前の差し替え・627秒／633秒で切り替えて作った記録・l2の記録の欠落と改変・突破役の差し替え・ひもの内側での差し替え・D2担当での差し替え・自機MWS中の差し替え・守り役の取り違え・
    記録のnn_turnの改変・距離の改変・守りの位置20kmで作った記録・turnの選び違い・L1の記録の欠落 → 不合格
あわせて、Q1の実記録にL2の規則を当てたときの差し替えの行数と、仕組みの確認の値（守りが働く試合・90秒の戻り。土台の値）を数える。
軌跡を変えた反実は作れないので、差し替えの行数は実際より多めに出る。性能やnative互換性の証拠ではない。"""
import hashlib,json,lzma,math,shutil,statistics,sys,tempfile
from pathlib import Path
from common import HERE,ROOT,read
sys.path.insert(0,str(HERE/'helpers'))
import l1_reference as l1
import l2_reference as l2
from s1_check import verify,nearest,angle
Q1E=ROOT/'experiments/2026-11-24_q1-exploration'
def rows(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def write_stream(dest,data):
    raw=b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in data)
    with lzma.open(dest/'s1_legal.jsonl.xz','wb') as f:f.write(raw)
    m=read(dest/'s1_probe_manifest.json');h=hashlib.sha256()
    for line in raw.splitlines(keepends=True):h.update(line)
    m['stream'].update(uncompressed_sha256=h.hexdigest(),uncompressed_bytes=len(raw),rows=len(data))
    (dest/'s1_probe_manifest.json').write_text(json.dumps(m))


def body_turn(r,bearing):
    """s1_checkと同じ式：自チーム座標の方位を、記録した基底で機体基準の角へ変換し、turn表の最も近い値を選ぶ。"""
    wanted=[math.cos(bearing)*a+math.sin(bearing)*b for a,b in zip(*r['team_basis'])]
    body=math.atan2(sum(a*b for a,b in zip(wanted,r['body_basis'][1])),sum(a*b for a,b in zip(wanted,r['body_basis'][0])))
    return body,nearest(r['turn_table'],body,r['nn_action']['turn'])


def set_turn(r,turn):
    """deployの記録（last_action_obs・dstDir）を turn の方位へ揃える（自機MWSなしの行だけ。s1_checkの期待式と同じ）。"""
    delta=r['turn_table'][turn];direction=[math.cos(delta)*a+math.sin(delta)*b for a,b in zip(*r['body_basis'])]
    az=math.atan2(direction[1],direction[0]);r['applied_action']['turn']=turn;r['decision']['applied_turn']=turn
    r['last_action_obs'][0]=az;norm=math.hypot(r['dstDir'][0],r['dstDir'][1]) or 1.0
    r['dstDir'][0]=norm*math.cos(az);r['dstDir'][1]=norm*math.sin(az)


def convert(data,station=None,switch=630.0):
    """各行を、L2の規則（switch 秒より前は何もしない、以降はL1の守り役の規則。守りの位置 station、既定は l1.STATION_AHEAD_M）で作り直す。
    target・pitch はQ1の記録のまま。l2 の記録は設計の切り替え時刻630秒で付ける（switch を変えた記録は検査で不合格になるはず）。"""
    out=[];applied=0;old=l1.STATION_AHEAD_M
    if station is not None:l1.STATION_AHEAD_M=station
    try:
        for r in data:
            r=json.loads(json.dumps(r));s=r['input'];d=r['decision'];before=r['applied_action']['turn']
            p1=d.get('p1');assigned=None if p1 is None or str(p1.get('reason')).startswith('invalid') else bool(p1['applied'])
            got=l2.keep() if l2.before_switch(s['t'],switch) else l1.decide(s['own'],[(f['name'],tuple(f['p']),f['ammo']) for f in s['friends']],tuple(s['escort']['p']),d.get('strikers'),assigned,s['own_mws'])
            rec=dict(got,nn_turn=before,applied_turn=before)
            if got['applied']:
                body,turn=body_turn(r,got['bearing']);rec.update(body_relative_bearing=body,applied_turn=turn);set_turn(r,turn)
            d['l1']=rec;d['l2']=dict(switch_time=630.0,active=float(s['t'])>=630.0);applied+=got['applied'];out.append(r)
    finally:l1.STATION_AHEAD_M=old
    return out,applied


def expect_violation(tmp,data,variant='L2'):
    (tmp/'card.json').write_text(json.dumps(dict(read(tmp/'card.json'),variant=variant)));write_stream(tmp,data)
    try:verify(tmp)
    except AssertionError:return True
    return False


def main():
    plan=read(Q1E/'plan.json');cards=[]
    for job in plan['jobs'][:6]:
        acc=read(Q1E/'accepted'/(job['id']+'.json'));root=Path(acc['output_root']);root=root if root.is_absolute() else Q1E/root
        for c in acc['checks']:
            if c['card']['block']=='G' and c['card']['variant']=='Q1':cards.append((c['card'],root/'matches'/c['card']['card_id']))
    from l2_verify import mechanism_values
    per=[];counted={};base_active=0;base_closing=[]
    for card,src in cards:
        data=rows(src/'s1_legal.jsonl.xz');conv,n=convert(data);per.append(n);counted[card['card_id']]=n
        act,clos,_=mechanism_values([r for r in data if r['kind']=='deploy']);base_active+=act
        if clos is not None:base_closing.append(clos)
    card,src=max(cards,key=lambda cs:counted[cs[0]['card_id']])
    tmp=Path(tempfile.mkdtemp())/'m';shutil.copytree(src,tmp)
    a=verify(tmp);assert a['status']=='passed' and a['rules']['l1_records']==0 and a['rules']['q1_records']==a['records'] and a['rules']['n1_records']==0
    assert a['rules']['l2_active'] and a['rules']['station_distances_t630'],'the source match runs past 630 s with an armed support'
    data,n=convert(rows(tmp/'s1_legal.jsonl.xz'));assert n>0
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='L2')));write_stream(tmp,data)
    b=verify(tmp);assert b['status']=='passed' and b['rules']['l1_applied']==n and b['rules']['l1_records']==b['records'] and b['rules']['l1_boundary']==0 and b['rules']['l1_invalid']==0,b['rules']
    assert b['rules']['l2_applied_before_switch']==0 and b['rules']['l2_before_rows']>0 and b['rules']['l2_after_rows']>0 and b['rules']['l2_before_rows']+b['rules']['l2_after_rows']==b['records']
    assert all(b['rules'][k]==a['rules'][k] for k in ('dual_extra','held','assigned_rows','w2_applied','w2_records','q1_applied','q1_records','station_distances_t630','l2_active','l2_closing_km'))
    assert b['actual_turn_changes']>a['actual_turn_changes']
    checks={}
    checks['L2_records_checked_as_Q1']=expect_violation(tmp,data,'Q1')
    def mutate(fn):
        bad=json.loads(json.dumps(data));fn(bad);return expect_violation(tmp,bad)
    def force(r):
        """記録を「差し替えた」形にする（距離・方位は守りの位置へ向けた値、turnは変換どおり）。"""
        s=r['input'];S=l1.station(s['escort']['p']);me=next(f for f in s['friends'] if f['name']==s['own'])
        bearing=math.atan2(S[1]-me['p'][1],S[0]-me['p'][0]);body,turn=body_turn(r,bearing)
        r['decision']['l1'].update(applied=True,guard=s['own'],station=list(S),distance=l1.horizontal(me['p'],S),bearing=bearing,reason='return to the station',
                                   body_relative_bearing=body,applied_turn=turn)
        set_turn(r,turn)
    def striker(bad):
        r=next(r for r in bad if r['decision']['strikers'] and r['input']['own'] in r['decision']['strikers'])
        r['decision']['l1'].update(applied=True,guard=r['input']['own'],reason='return to the station')
    def leash(bad):
        force(next(r for r in bad if r['decision']['l1']['reason']=='within the leash'))
    def assigned(bad):
        force(next(r for r in bad if r['decision']['l1']['reason']=='D2 assigned'))
    def mws(bad):
        r=next(r for r in bad if r['decision']['l1']['reason']=='own MWS');r['decision']['l1'].update(applied=True,reason='return to the station')
    def not_guard(bad):
        force(next(r for r in bad if r['decision']['l1']['reason']=='not the guard' and not r['input']['own_mws'] and not r['decision']['p1']['applied']))
    def wrong_guard(bad):
        r=next(r for r in bad if r['decision']['l1']['reason']=='not the guard');r['decision']['l1']['guard']=r['input']['own']
    def nn_altered(bad):
        r=next(r for r in bad if r['decision']['l1']['applied']);r['decision']['l1']['nn_turn']=(r['decision']['l1']['nn_turn']+1)%len(r['turn_table'])
    def distance_altered(bad):
        r=next(r for r in bad if r['decision']['l1']['applied']);r['decision']['l1']['distance']+=1.0
    def turn_off_by_one(bad):
        r=next(r for r in bad if r['decision']['l1']['applied'] and 0<r['decision']['l1']['applied_turn']<len(r['turn_table'])-1)
        t=r['decision']['l1']['applied_turn']+1;r['decision']['l1']['applied_turn']=t;set_turn(r,t)
    def l1_missing(bad):
        del next(r for r in bad if r['decision']['l1']['applied'])['decision']['l1']
    def before_switch_turn(bad):
        # 630秒より前の、守り役になりうる支援機の行（D2担当・MWSでない）を差し替えた形にする
        r=next(r for r in bad if r['input']['t']<630 and r['decision']['strikers'] and r['input']['own'] not in r['decision']['strikers'] and not r['input']['own_mws'] and not r['decision']['p1']['applied']
               and l1.decide(r['input']['own'],[(f['name'],tuple(f['p']),f['ammo']) for f in r['input']['friends']],tuple(r['input']['escort']['p']),r['decision']['strikers'],False,False)['applied'])
        force(r)
    def before_switch_record(bad):
        r=next(r for r in bad if r['input']['t']<630);r['decision']['l1']['reason']='not the guard'
    def l2_missing(bad):
        del next(r for r in bad if r['input']['t']>=630)['decision']['l2']
    def l2_active_wrong(bad):
        r=next(r for r in bad if r['input']['t']<630);r['decision']['l2']['active']=True
    def l2_switch_wrong(bad):
        r=next(r for r in bad if r['input']['t']>=630);r['decision']['l2']['switch_time']=600.0
    for name,fn in (('striker_turn',striker),('within_leash_turn',leash),('D2_assigned_turn',assigned),('own_MWS_turn',mws),('not_guard_turn',not_guard),
                    ('wrong_guard_record',wrong_guard),('l1_nn_turn_altered',nn_altered),('l1_distance_altered',distance_altered),('turn_off_by_one',turn_off_by_one),('l1_record_missing',l1_missing),
                    ('turn_before_the_switch',before_switch_turn),('guard_record_before_the_switch',before_switch_record),('l2_record_missing',l2_missing),
                    ('l2_active_before_the_switch',l2_active_wrong),('l2_switch_time_altered',l2_switch_wrong)):
        try:checks[name]=mutate(fn)
        except StopIteration:
            # この試合に該当する行が無ければ、差し替えの多い順に別の試合（同じく630秒を越えるQ1の記録）で試す
            checks[name]='no such row in the checked matches'
            for c2,src2 in sorted(cards,key=lambda cs:-counted[cs[0]['card_id']])[1:12]:
                if counted[c2['card_id']]==0:break
                tmp2=Path(tempfile.mkdtemp())/'m';shutil.copytree(src2,tmp2);d2,_=convert(rows(tmp2/'s1_legal.jsonl.xz'))
                (tmp2/'card.json').write_text(json.dumps(dict(c2,variant='L2')));write_stream(tmp2,d2);assert verify(tmp2)['status']=='passed'
                bad=json.loads(json.dumps(d2))
                try:fn(bad)
                except StopIteration:continue
                checks[name]=expect_violation(tmp2,bad);break
    # L1探索の実記録（Kaggleで動いたL1 adapter）を、630秒より前の差し替えを戻してL2の形にし、検査器に通す。
    # 630秒以降に「ひもの内側」「自機MWS中」の守り役の行があるので、その2つの変異もここで試す
    L1E=ROOT/'experiments/2026-11-26_l1-exploration';acc=read(L1E/'accepted'/'exploration_0.json');root=Path(acc['output_root'])
    real=None
    for c in acc['checks']:
        if c['card']['block']!='G' or c['card']['variant']!='L1':continue
        d1=rows(root/'matches'/c['card']['card_id']/'s1_legal.jsonl.xz');late=[r for r in d1 if r['kind']=='deploy' and r['input']['t']>=630]
        if any(r['decision']['l1']['reason']=='within the leash' and r['decision']['l1']['guard']==r['input']['own'] for r in late) and any(r['decision']['l1']['reason']=='own MWS' for r in late):
            real=(c['card'],root/'matches'/c['card']['card_id'],d1);break
    assert real is not None
    c1,src1,d1=real;conv1=[]
    for r in d1:
        r=json.loads(json.dumps(r))
        if r['kind']=='deploy':
            rec=r['decision']['l1'];base=rec['nn_turn']
            if r['input']['t']<630:
                if rec['applied']:set_turn(r,base)
                r['decision']['l1']=dict(l2.keep(),nn_turn=base,applied_turn=base)
            r['decision']['l2']=dict(switch_time=630.0,active=r['input']['t']>=630)
        conv1.append(r)
    tmp1=Path(tempfile.mkdtemp())/'m';shutil.copytree(src1,tmp1);(tmp1/'card.json').write_text(json.dumps(dict(c1,variant='L2')));write_stream(tmp1,conv1)
    m1=read(tmp1/'s1_probe_manifest.json')
    for v in m1['modules'].values():
        if v['S1']:v['arm_flags']=dict(v['arm_flags'],GUARD_AFTER_S=630.0)
    (tmp1/'s1_probe_manifest.json').write_text(json.dumps(m1))
    r1=verify(tmp1);assert r1['status']=='passed' and r1['rules']['l1_applied']>0 and r1['rules']['l2_applied_before_switch']==0,r1['rules']
    real_counts={k:r1['rules'][k] for k in ('l1_applied','l1_within_leash','l1_mws_guard','l2_before_rows','l2_after_rows','l2_active','l2_closing_km')}
    def leash_real(bad):
        force(next(r for r in bad if r['kind']=='deploy' and r['input']['t']>=630 and r['decision']['l1']['reason']=='within the leash' and r['decision']['l1']['guard']==r['input']['own']))
    def mws_real(bad):
        r=next(r for r in bad if r['kind']=='deploy' and r['input']['t']>=630 and r['decision']['l1']['reason']=='own MWS');r['decision']['l1'].update(applied=True,reason='return to the station')
    for name,fn in (('within_leash_turn',leash_real),('own_MWS_turn',mws_real)):
        bad=json.loads(json.dumps(conv1));fn(bad);checks[name]=expect_violation(tmp1,bad)
    s20,_=convert(rows(src/'s1_legal.jsonl.xz'),20000.)
    checks['station_20km_record']=expect_violation(tmp,s20)
    for sw in (627.0,633.0,0.0):
        other,_=convert(rows(src/'s1_legal.jsonl.xz'),switch=sw);checks['switch_%g_s_record'%sw]=expect_violation(tmp,other)
    write_stream(tmp,data);(tmp/'card.json').write_text(json.dumps(dict(card,variant='L2')))
    assert all(v is True for v in checks.values()),checks
    print(json.dumps(dict(status='passed',source_match=card['card_id'],rows=a['records'],
               converted={k:b['rules'][k] for k in ('l1_records','l1_applied','l1_same_turn','l1_guard_rows','l1_within_leash','l1_not_guard','l1_assigned_guard','l1_mws_guard','l1_no_armed','l1_guard_launch_rows','l1_guard_changes','l1_boundary')},
               real_L1_records_as_L2=dict(source=c1['card_id'],**real_counts),violations_rejected=checks,counterfactual_l2_rows_per_Q1_match=dict(matches=len(per),mean=sum(per)/len(per),min=min(per),max=max(per),active_matches=base_active,
                   rows_per_active=sum(per)/base_active if base_active else None),
               baseline_closing_90s_km=dict(matches=len(base_closing),median=statistics.median(base_closing) if base_closing else None)),indent=1))


if __name__=='__main__':main()
