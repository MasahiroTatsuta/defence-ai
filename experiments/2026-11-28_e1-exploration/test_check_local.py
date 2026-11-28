"""Notebook内の検査（helpers/s1_check.py → e1_verify.check_match → l2_verify.check_match(·,'L2') → q1_verify → …）を、L2探索で実際に記録されたL2の試合（Gブロック）で手元実行する。
(1) L2の記録をそのまま土台L2として検査 → 合格（E1の記録0）
(2) 同じ記録をE1の形へ変換（各行の合法入力に e1_reference.decide を当て、差し替えの行は target を0にする）→ 合格、e1_applied が一致
(3) 違反：E1の記録をL2として検査・40km以内の護衛の航跡での差し替え・護衛でない航跡での差し替え・記録のnn_targetの改変・記録の距離の改変・
    閾値35km／45kmで作った記録・水平距離で作った記録・E1の記録の欠落・target を0以外へ変える記録 → 不合格
あわせて、L2の実記録にE1の規則を当てたときの差し替えの行数（E1の1試合あたりの見込み）を数える。軌跡を変えた反実は作れないので目安。性能やnative互換性の証拠ではない。"""
import hashlib,json,lzma,math,shutil,sys,tempfile
from pathlib import Path
from common import HERE,ROOT,read
sys.path.insert(0,str(HERE/'helpers'))
import e1_reference as e1
from s1_reference import is_escort_track
from s1_check import verify
L2E=ROOT/'experiments/2026-11-27_l2-exploration'
def rows(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def write_stream(dest,data):
    raw=b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in data)
    with lzma.open(dest/'s1_legal.jsonl.xz','wb') as f:f.write(raw)
    m=read(dest/'s1_probe_manifest.json');h=hashlib.sha256()
    for line in raw.splitlines(keepends=True):h.update(line)
    m['stream'].update(uncompressed_sha256=h.hexdigest(),uncompressed_bytes=len(raw),rows=len(data))
    (dest/'s1_probe_manifest.json').write_text(json.dumps(m))


def convert(data,limit=None,horizontal=False):
    """各行を、E1の規則（距離の閾値 limit、既定は e1.HOLD_RANGE_M）で作り直す。turn・pitch はL2の記録のまま。"""
    out=[];applied=0;old=e1.HOLD_RANGE_M
    if limit is not None:e1.HOLD_RANGE_M=limit
    try:
        for r in data:
            r=json.loads(json.dumps(r))
            if r['kind']=='deploy' and r.get('S1'):
                s=r['input'];d=r['decision']
                me=next(f for f in s['friends'] if f['name']==s['own']);before=d['q1']['applied_target']
                own_p=tuple(me['p'])
                if horizontal:
                    k=before
                    if 1<=k<=len(s['enemies']):own_p=(own_p[0],own_p[1],s['enemies'][k-1][0][2])   # 高度差を消して水平距離にする
                got=e1.decide(before,d.get('strikers'),own_p,s['enemies'],5,is_escort_track)
                if horizontal and got['range'] is not None:got=dict(got,range=math.dist(me['p'],s['enemies'][before-1][0]))
                d['e1']=dict(got,nn_target=before);r['applied_action']['target']=got['applied_target'];applied+=got['applied']
            out.append(r)
    finally:e1.HOLD_RANGE_M=old
    return out,applied


def expect_violation(tmp,data,variant='E1'):
    (tmp/'card.json').write_text(json.dumps(dict(read(tmp/'card.json'),variant=variant)));write_stream(tmp,data)
    try:verify(tmp)
    except AssertionError:return True
    return False


def main():
    plan=read(L2E/'plan.json');cards=[];per=[]
    for job in plan['jobs'][:3]:
        acc=read(L2E/'accepted'/(job['id']+'.json'));root=Path(acc['output_root']);root=root if root.is_absolute() else L2E/root
        for c in acc['checks']:
            if c['card']['block']=='G' and c['card']['variant']=='L2':cards.append((c['card'],root/'matches'/c['card']['card_id']))
    counted={}
    for card,src in cards:n=convert(rows(src/'s1_legal.jsonl.xz'))[1];per.append(n);counted[card['card_id']]=n
    card,src=max(cards,key=lambda cs:counted[cs[0]['card_id']])
    tmp=Path(tempfile.mkdtemp())/'m';shutil.copytree(src,tmp)
    a=verify(tmp);assert a['status']=='passed' and a['rules']['e1_records']==0 and a['rules']['l1_records']==a['records'] and a['rules']['q1_records']==a['records'] and a['rules']['n1_records']==0
    data,n=convert(rows(tmp/'s1_legal.jsonl.xz'));assert n>0
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='E1')));write_stream(tmp,data)
    m=read(tmp/'s1_probe_manifest.json')
    for v in m['modules'].values():
        if v['S1']:v['arm_flags']=dict(v['arm_flags'],ESCORT_RANGE_HOLD=True)
    (tmp/'s1_probe_manifest.json').write_text(json.dumps(m))
    b=verify(tmp);assert b['status']=='passed' and b['rules']['e1_applied']==n and b['rules']['e1_records']==b['records'] and b['rules']['e1_boundary']==0 and b['rules']['e1_invalid']==0,b['rules']
    assert b['rules']['e1_striker_applied']+b['rules']['e1_support_applied']==n
    assert all(b['rules'][k]==a['rules'][k] for k in ('dual_extra','held','assigned_rows','w2_applied','w2_records','q1_applied','q1_records','l1_applied','l1_records'))
    checks={}
    checks['E1_records_checked_as_L2']=expect_violation(tmp,data,'L2')
    def mutate(fn):
        bad=json.loads(json.dumps(data));fn(bad);return expect_violation(tmp,bad)
    dep=lambda bad:[r for r in bad if r['kind']=='deploy' and r.get('S1')]
    def hold(r):
        r['decision']['e1'].update(applied=True,applied_target=0,reason='hold fire on a distant escort track');r['applied_action']['target']=0
    def within(bad):
        hold(next(r for r in dep(bad) if r['decision']['e1']['reason']=='escort within range'))
    def not_escort(bad):
        r=next(r for r in dep(bad) if r['decision']['e1']['reason']=='not an escort track');hold(r)
    def nn_altered(bad):
        r=next(r for r in dep(bad) if r['decision']['e1']['applied']);r['decision']['e1']['nn_target']=0
    def range_altered(bad):
        r=next(r for r in dep(bad) if r['decision']['e1']['applied']);r['decision']['e1']['range']+=1.0
    def e1_missing(bad):
        del next(r for r in dep(bad) if r['decision']['e1']['applied'])['decision']['e1']
    def other_target(bad):
        r=next(r for r in dep(bad) if r['decision']['e1']['applied']);k=r['decision']['e1']['nn_target'];t=1 if k!=1 else 2
        r['decision']['e1']['applied_target']=t;r['applied_action']['target']=t
    for name,fn in (('within_40km_hold',within),('non_escort_hold',not_escort),('e1_nn_target_altered',nn_altered),('e1_range_altered',range_altered),
                    ('e1_record_missing',e1_missing),('target_changed_to_other_track',other_target)):
        try:checks[name]=mutate(fn)
        except StopIteration:
            checks[name]='no such row in the checked matches'
            for c2,src2 in sorted(cards,key=lambda cs:-counted[cs[0]['card_id']])[1:12]:
                tmp2=Path(tempfile.mkdtemp())/'m';shutil.copytree(src2,tmp2);d2,_=convert(rows(tmp2/'s1_legal.jsonl.xz'))
                (tmp2/'card.json').write_text(json.dumps(dict(c2,variant='E1')));write_stream(tmp2,d2)
                m2=read(tmp2/'s1_probe_manifest.json')
                for v in m2['modules'].values():
                    if v['S1']:v['arm_flags']=dict(v['arm_flags'],ESCORT_RANGE_HOLD=True)
                (tmp2/'s1_probe_manifest.json').write_text(json.dumps(m2));assert verify(tmp2)['status']=='passed'
                bad=json.loads(json.dumps(d2))
                try:fn(bad)
                except StopIteration:continue
                checks[name]=expect_violation(tmp2,bad);break
    # 閾値・距離の測り方を変えた記録：判断（applied）が本来の規則と分かれる試合を探して検査に通す
    flags=lambda d:[r['decision']['e1']['applied'] for r in d if r['kind']=='deploy' and r.get('S1')]
    for label,kw in (('limit_35km_record',dict(limit=35000.)),('limit_45km_record',dict(limit=45000.)),('horizontal_distance_record',dict(horizontal=True))):
        checks[label]='no match where the decision differs'
        for c2,src2 in sorted(cards,key=lambda cs:-counted[cs[0]['card_id']]):
            raw=rows(src2/'s1_legal.jsonl.xz');good,_=convert(raw);other,_=convert(raw,**kw)
            if flags(good)==flags(other):continue
            tmp2=Path(tempfile.mkdtemp())/'m';shutil.copytree(src2,tmp2);(tmp2/'card.json').write_text(json.dumps(dict(c2,variant='E1')))
            m2=read(tmp2/'s1_probe_manifest.json')
            for v in m2['modules'].values():
                if v['S1']:v['arm_flags']=dict(v['arm_flags'],ESCORT_RANGE_HOLD=True)
            (tmp2/'s1_probe_manifest.json').write_text(json.dumps(m2));write_stream(tmp2,good);assert verify(tmp2)['status']=='passed'
            checks[label]=expect_violation(tmp2,other);break
    write_stream(tmp,data);(tmp/'card.json').write_text(json.dumps(dict(card,variant='E1')))
    assert all(v is True for v in checks.values()),checks
    print(json.dumps(dict(status='passed',source_match=card['card_id'],rows=a['records'],
               converted={k:b['rules'][k] for k in ('e1_records','e1_applied','e1_striker_applied','e1_support_applied','e1_kept_within','e1_escort_target_rows','e1_boundary')},
               violations_rejected=checks,counterfactual_e1_rows_per_L2_match=dict(matches=len(per),mean=sum(per)/len(per),min=min(per),max=max(per))),indent=1))


if __name__=='__main__':main()
