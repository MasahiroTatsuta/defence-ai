"""Notebook内の検査（helpers/s1_check.py → l1_verify.check_match → q1_verify.check_match(·,'Q1') → …）を、Q1探索で実際に記録されたQ1の試合（Gブロック）で手元実行する。
(1) Q1の記録をそのまま土台Q1として検査 → 合格（L1の記録0）
(2) 同じ記録をL1の形へ変換（各行の合法入力に l1_reference.decide を当て、差し替えの行は記録した基底で機体基準へ変換して turn を選び、
    deployの記録 last_action_obs・dstDir もその turn の方位に揃える）→ 合格、l1_applied が一致
(3) 違反：L1の記録をQ1として検査・突破役の差し替え・ひもの内側での差し替え・D2担当での差し替え・自機MWS中の差し替え・守り役の取り違え・
    記録のnn_turnの改変・距離の改変・守りの位置20kmで作った記録・turnの選び違い・L1の記録の欠落 → 不合格
あわせて、Q1の実記録にL1の規則を当てたときの差し替えの行数と、300秒以降の守りの位置への最寄り距離（土台の値）を数える。
軌跡を変えた反実は作れないので、差し替えの行数は実際より多めに出る。性能やnative互換性の証拠ではない。"""
import hashlib,json,lzma,math,shutil,statistics,sys,tempfile
from pathlib import Path
from common import HERE,ROOT,read
sys.path.insert(0,str(HERE/'helpers'))
import l1_reference as l1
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


def convert(data,station=None):
    """各行を、L1の守り役の規則（守りの位置 station、既定は l1.STATION_AHEAD_M）で作り直す。target・pitch はQ1の記録のまま。"""
    out=[];applied=0;old=l1.STATION_AHEAD_M
    if station is not None:l1.STATION_AHEAD_M=station
    try:
        for r in data:
            r=json.loads(json.dumps(r));s=r['input'];d=r['decision'];before=r['applied_action']['turn']
            p1=d.get('p1');assigned=None if p1 is None or str(p1.get('reason')).startswith('invalid') else bool(p1['applied'])
            got=l1.decide(s['own'],[(f['name'],tuple(f['p']),f['ammo']) for f in s['friends']],tuple(s['escort']['p']),d.get('strikers'),assigned,s['own_mws'])
            rec=dict(got,nn_turn=before,applied_turn=before)
            if got['applied']:
                body,turn=body_turn(r,got['bearing']);rec.update(body_relative_bearing=body,applied_turn=turn);set_turn(r,turn)
            d['l1']=rec;applied+=got['applied'];out.append(r)
    finally:l1.STATION_AHEAD_M=old
    return out,applied


def expect_violation(tmp,data,variant='L1'):
    (tmp/'card.json').write_text(json.dumps(dict(read(tmp/'card.json'),variant=variant)));write_stream(tmp,data)
    try:verify(tmp)
    except AssertionError:return True
    return False


def main():
    plan=read(Q1E/'plan.json');cards=[]
    for job in plan['jobs'][:3]:
        acc=read(Q1E/'accepted'/(job['id']+'.json'));root=Path(acc['output_root']);root=root if root.is_absolute() else Q1E/root
        for c in acc['checks']:
            if c['card']['block']=='G' and c['card']['variant']=='Q1':cards.append((c['card'],root/'matches'/c['card']['card_id']))
    per=[];base_station=[];counted={}
    for card,src in cards:
        data=rows(src/'s1_legal.jsonl.xz');conv,n=convert(data);per.append(n);counted[card['card_id']]=n
        seen=set()
        for r in data:
            t=r['input']['t'];st_=r['decision'].get('strikers')
            if t in seen or t<300 or st_ is None:continue
            seen.add(t);g,_,dist,k=l1.guard_of([(f['name'],f['p'],f['ammo']) for f in r['input']['friends']],st_,r['input']['escort']['p'])
            if k:base_station.append(dist)
    card,src=max(cards,key=lambda cs:counted[cs[0]['card_id']])
    tmp=Path(tempfile.mkdtemp())/'m';shutil.copytree(src,tmp)
    a=verify(tmp);assert a['status']=='passed' and a['rules']['l1_records']==0 and a['rules']['q1_records']==a['records'] and a['rules']['n1_records']==0
    assert a['rules']['station_distances_t300'],'baseline station distances'
    data,n=convert(rows(tmp/'s1_legal.jsonl.xz'));assert n>0
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='L1')));write_stream(tmp,data)
    b=verify(tmp);assert b['status']=='passed' and b['rules']['l1_applied']==n and b['rules']['l1_records']==b['records'] and b['rules']['l1_boundary']==0 and b['rules']['l1_invalid']==0,b['rules']
    assert all(b['rules'][k]==a['rules'][k] for k in ('dual_extra','held','assigned_rows','w2_applied','w2_records','q1_applied','q1_records','station_distances_t300'))
    assert b['actual_turn_changes']>a['actual_turn_changes']
    checks={}
    checks['L1_records_checked_as_Q1']=expect_violation(tmp,data,'Q1')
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
    for name,fn in (('striker_turn',striker),('within_leash_turn',leash),('D2_assigned_turn',assigned),('own_MWS_turn',mws),('not_guard_turn',not_guard),
                    ('wrong_guard_record',wrong_guard),('l1_nn_turn_altered',nn_altered),('l1_distance_altered',distance_altered),('turn_off_by_one',turn_off_by_one),('l1_record_missing',l1_missing)):
        try:checks[name]=mutate(fn)
        except StopIteration:checks[name]='no such row in this match'
    s20,_=convert(rows(src/'s1_legal.jsonl.xz'),20000.)
    checks['station_20km_record']=expect_violation(tmp,s20)
    write_stream(tmp,data);(tmp/'card.json').write_text(json.dumps(dict(card,variant='L1')))
    assert all(v is True for v in checks.values()),checks
    print(json.dumps(dict(status='passed',source_match=card['card_id'],rows=a['records'],
               converted={k:b['rules'][k] for k in ('l1_records','l1_applied','l1_same_turn','l1_guard_rows','l1_within_leash','l1_not_guard','l1_assigned_guard','l1_mws_guard','l1_no_armed','l1_guard_launch_rows','l1_guard_changes','l1_boundary')},
               violations_rejected=checks,counterfactual_l1_rows_per_Q1_match=dict(matches=len(per),mean=sum(per)/len(per),min=min(per),max=max(per)),
               baseline_station_t300=dict(frames=len(base_station),median_km=statistics.median(base_station)/1e3,share_within_30km=sum(x<=30000 for x in base_station)/len(base_station))),indent=1))


if __name__=='__main__':main()
