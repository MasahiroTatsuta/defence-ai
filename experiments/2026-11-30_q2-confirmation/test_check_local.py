"""Notebook内の検査（helpers/s1_check.py → q2_verify.check_match → e1_verify.check_match(·,'E1') → l2_verify → q1_verify → …）を、E1探索で実際に記録されたE1の試合（Gブロック）で手元実行する。
(1) E1の記録をそのまま土台E1として検査 → 合格（Q2の記録0）
(2) 同じ記録をQ2の形へ変換（各行の合法入力に q2_reference.decide を当て、差し替えの行は target を0にする）→ 合格、q2_applied が一致
(3) 違反：Q2の記録をE1として検査・接近300m/s以上の航跡での差し替え・護衛の航跡での差し替え・支援機での差し替え・記録のnn_targetの改変・記録の接近速度の改変・
    閾値250／350m/sで作った記録・水平の接近速度で作った記録・自機の速度を無視して作った記録・Q2の記録の欠落・target を0以外へ変える記録 → 不合格
あわせて、E1の実記録にQ2の規則を当てたときの差し替えの行数（Q2の1試合あたりの見込み）を数える。軌跡を変えた反実は作れないので目安。性能やnative互換性の証拠ではない。"""
import hashlib,json,lzma,math,shutil,sys,tempfile
from pathlib import Path
from common import HERE,ROOT,read
sys.path.insert(0,str(HERE/'helpers'))
import q2_reference as q2
from s1_reference import is_escort_track
from s1_check import verify
E1E=ROOT/'experiments/2026-11-28_e1-exploration'
def rows(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def write_stream(dest,data):
    raw=b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in data)
    with lzma.open(dest/'s1_legal.jsonl.xz','wb') as f:f.write(raw)
    m=read(dest/'s1_probe_manifest.json');h=hashlib.sha256()
    for line in raw.splitlines(keepends=True):h.update(line)
    m['stream'].update(uncompressed_sha256=h.hexdigest(),uncompressed_bytes=len(raw),rows=len(data))
    (dest/'s1_probe_manifest.json').write_text(json.dumps(m))


def convert(data,limit=None,horizontal=False,ignore_own_velocity=False):
    """各行を、Q2の規則（接近速度の閾値 limit、既定は q2.CLOSING_MIN_MPS）で作り直す。turn・pitch はE1の記録のまま。
    horizontal：接近速度を水平成分だけで測る（変異）。ignore_own_velocity：自機の速度を0として測る（変異）。"""
    out=[];applied=0;old=q2.CLOSING_MIN_MPS
    if limit is not None:q2.CLOSING_MIN_MPS=limit
    try:
        for r in data:
            r=json.loads(json.dumps(r))
            if r['kind']=='deploy' and r.get('S1'):
                s=r['input'];d=r['decision']
                me=next(f for f in s['friends'] if f['name']==s['own']);before=d['e1']['applied_target']
                own_p=tuple(me['p']);own_v=(0.,0.,0.) if ignore_own_velocity else tuple(me['v'])
                enemies=[(tuple(p),tuple(v)) for p,v in s['enemies']]
                if horizontal and 1<=before<=len(enemies):
                    p,v=enemies[before-1];own_p=(own_p[0],own_p[1],p[2]);own_v=(own_v[0],own_v[1],v[2])   # 高度差・垂直速度の差を消して水平の接近速度にする
                got=q2.decide(s['own'],before,d.get('strikers'),own_p,own_v,enemies,5,is_escort_track)
                d['q2']=dict(got,nn_target=before);r['applied_action']['target']=got['applied_target'];applied+=got['applied']
            out.append(r)
    finally:q2.CLOSING_MIN_MPS=old
    return out,applied


def set_q2_card(dest,card):
    (dest/'card.json').write_text(json.dumps(dict(card,variant='Q2')))
    m=read(dest/'s1_probe_manifest.json')
    for v in m['modules'].values():
        if v['S1']:v['arm_flags']=dict(v['arm_flags'],STRIKER_CLOSING_DISCIPLINE=True)
    (dest/'s1_probe_manifest.json').write_text(json.dumps(m))


def expect_violation(tmp,data,variant='Q2'):
    (tmp/'card.json').write_text(json.dumps(dict(read(tmp/'card.json'),variant=variant)));write_stream(tmp,data)
    try:verify(tmp)
    except AssertionError:return True
    return False


def main():
    plan=read(E1E/'plan.json');cards=[];per=[]
    for job in plan['jobs'][:3]:
        acc=read(E1E/'accepted'/(job['id']+'.json'));root=Path(acc['output_root']);root=root if root.is_absolute() else E1E/root
        for c in acc['checks']:
            if c['card']['block']=='G' and c['card']['variant']=='E1':cards.append((c['card'],root/'matches'/c['card']['card_id']))
    counted={}
    for card,src in cards:n=convert(rows(src/'s1_legal.jsonl.xz'))[1];per.append(n);counted[card['card_id']]=n
    card,src=max(cards,key=lambda cs:counted[cs[0]['card_id']])
    tmp=Path(tempfile.mkdtemp())/'m';shutil.copytree(src,tmp)
    a=verify(tmp);assert a['status']=='passed' and a['rules']['q2_records']==0 and a['rules']['e1_records']==a['records'] and a['rules']['l1_records']==a['records'] and a['rules']['q1_records']==a['records'] and a['rules']['n1_records']==0
    data,n=convert(rows(tmp/'s1_legal.jsonl.xz'));assert n>0
    set_q2_card(tmp,card);write_stream(tmp,data)
    b=verify(tmp);assert b['status']=='passed' and b['rules']['q2_applied']==n and b['rules']['q2_records']==b['records'] and b['rules']['q2_boundary']==0 and b['rules']['q2_invalid']==0 and b['rules']['q2_support_applied']==0,b['rules']
    assert all(b['rules'][k]==a['rules'][k] for k in ('dual_extra','held','assigned_rows','w2_applied','w2_records','q1_applied','q1_records','l1_applied','l1_records','e1_applied','e1_records'))
    checks={}
    checks['Q2_records_checked_as_E1']=expect_violation(tmp,data,'E1')
    def mutate(fn):
        bad=json.loads(json.dumps(data));fn(bad);return expect_violation(tmp,bad)
    dep=lambda bad:[r for r in bad if r['kind']=='deploy' and r.get('S1')]
    def hold(r):
        r['decision']['q2'].update(applied=True,applied_target=0,reason='hold fire on a slow-closing track');r['applied_action']['target']=0
    def fast(bad):hold(next(r for r in dep(bad) if r['decision']['q2']['reason']=='closing fast enough'))
    def escort(bad):hold(next(r for r in dep(bad) if r['decision']['q2']['reason']=='escort track'))
    def support(bad):hold(next(r for r in dep(bad) if r['decision']['q2']['reason']=='not a striker' and r['decision']['q2']['nn_target']>=1))
    def nn_altered(bad):
        r=next(r for r in dep(bad) if r['decision']['q2']['applied']);r['decision']['q2']['nn_target']=0
    def closing_altered(bad):
        r=next(r for r in dep(bad) if r['decision']['q2']['applied']);r['decision']['q2']['closing']+=1.0
    def q2_missing(bad):
        del next(r for r in dep(bad) if r['decision']['q2']['applied'])['decision']['q2']
    def other_target(bad):
        r=next(r for r in dep(bad) if r['decision']['q2']['applied']);k=r['decision']['q2']['nn_target'];t=1 if k!=1 else 2
        r['decision']['q2']['applied_target']=t;r['applied_action']['target']=t
    for name,fn in (('fast_closing_hold',fast),('escort_track_hold',escort),('support_hold',support),('q2_nn_target_altered',nn_altered),('q2_closing_altered',closing_altered),
                    ('q2_record_missing',q2_missing),('target_changed_to_other_track',other_target)):
        try:checks[name]=mutate(fn)
        except StopIteration:
            checks[name]='no such row in the checked matches'
            for c2,src2 in sorted(cards,key=lambda cs:-counted[cs[0]['card_id']])[1:12]:
                tmp2=Path(tempfile.mkdtemp())/'m';shutil.copytree(src2,tmp2);d2,_=convert(rows(tmp2/'s1_legal.jsonl.xz'))
                set_q2_card(tmp2,c2);write_stream(tmp2,d2);assert verify(tmp2)['status']=='passed'
                bad=json.loads(json.dumps(d2))
                try:fn(bad)
                except StopIteration:continue
                checks[name]=expect_violation(tmp2,bad);break
    # 閾値・接近速度の測り方を変えた記録：判断（applied）が本来の規則と分かれる試合を探して検査に通す
    flags=lambda d:[r['decision']['q2']['applied'] for r in d if r['kind']=='deploy' and r.get('S1')]
    for label,kw in (('limit_250mps_record',dict(limit=250.)),('limit_350mps_record',dict(limit=350.)),('horizontal_closing_record',dict(horizontal=True)),('own_velocity_ignored_record',dict(ignore_own_velocity=True))):
        checks[label]='no match where the decision differs'
        for c2,src2 in sorted(cards,key=lambda cs:-counted[cs[0]['card_id']]):
            raw=rows(src2/'s1_legal.jsonl.xz');good,_=convert(raw);other,_=convert(raw,**kw)
            if flags(good)==flags(other):continue
            tmp2=Path(tempfile.mkdtemp())/'m';shutil.copytree(src2,tmp2);set_q2_card(tmp2,c2)
            write_stream(tmp2,good);assert verify(tmp2)['status']=='passed'
            checks[label]=expect_violation(tmp2,other);break
    write_stream(tmp,data);set_q2_card(tmp,card)
    assert all(v is True for v in checks.values()),checks
    print(json.dumps(dict(status='passed',source_match=card['card_id'],rows=a['records'],
               converted={k:b['rules'][k] for k in ('q2_records','q2_applied','q2_opening_applied','q2_applied_under_own_mws','q2_kept_fast','q2_striker_rows_with_target','q2_support_applied','q2_boundary')},
               violations_rejected=checks,counterfactual_q2_rows_per_E1_match=dict(matches=len(per),mean=sum(per)/len(per),min=min(per),max=max(per))),indent=1))


if __name__=='__main__':main()
