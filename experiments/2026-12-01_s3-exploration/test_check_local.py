"""Notebook内の検査（helpers/s1_check.py → s3_verify.check_match → (a) → Q2 → E1(b) → l2_verify.check_match(·,'L2') → …）を、Q2探索で実際に記録されたQ2の試合（Gブロック）で手元実行する。
(1) Q2の記録をそのまま土台Q2として検査 → 合格（S3の記録0、E1の上限の記録なし、pitchはNNのまま）
(2) 同じ記録をS3の形へ変換（各行の合法入力に、(b) s3_reference.decide_escort を高度で決めた上限で当て、その後の target に q2_reference.decide を当て直し、
    (a) s3_reference.decide_hold を当てて pitch を差し替え、deployが使うpitch（last_action_obs[1]）もその値にする）→ 合格、s3_applied が一致
(3) 違反：S3の記録をQ2として検査・保持高度11,000m／区切り500m／区切り1,000mで作った記録・介入していない行（自機MWS中など）でpitchを変えた・支援機のpitchを変えた・
    記録の高度の改変・deployが使ったpitchが古いまま・s3の記録の欠落・nn_pitchの改変、(b) 低空で60kmの上限で作った記録・上限の記録の改変・E1の高度の記録の改変・
    altitude・limit の無いE1の記録・40〜60kmの護衛の航跡を低空で残した記録 → 不合格
あわせて、Q2の実記録にS3の(a)を当てたときの差し替えの行数（S3の1試合あたりの見込み）を数える。軌跡を変えた反実は作れないので目安（実際のS3では突破役が高く飛ぶので(b)の行も変わる）。
性能やnative互換性の証拠ではない。"""
import hashlib,json,lzma,math,shutil,sys,tempfile
from pathlib import Path
from common import HERE,ROOT,read
sys.path.insert(0,str(HERE/'helpers'))
import s3_reference as s3
import q2_reference as q2
from s1_reference import is_escort_track
from s1_check import verify
Q2E=ROOT/'experiments/2026-11-30_q2-exploration'
def rows(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def write_stream(dest,data):
    raw=b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in data)
    with lzma.open(dest/'s1_legal.jsonl.xz','wb') as f:f.write(raw)
    m=read(dest/'s1_probe_manifest.json');h=hashlib.sha256()
    for line in raw.splitlines(keepends=True):h.update(line)
    m['stream'].update(uncompressed_sha256=h.hexdigest(),uncompressed_bytes=len(raw),rows=len(data))
    (dest/'s1_probe_manifest.json').write_text(json.dumps(m))


CONST=('HOLD_ALTITUDE_M','BAND_SMALL_M','BAND_LARGE_M','HIGH_ALTITUDE_M')
def convert(data,**patch):
    """各行を、S3の規則（patch で s3_reference の定数を変えた変異も作れる）で作り直す。turn はQ2の記録のまま。"""
    out=[];applied=0;old={k:getattr(s3,k) for k in CONST}
    for k,v in patch.items():assert k in CONST;setattr(s3,k,v)
    try:
        for r in data:
            r=json.loads(json.dumps(r))
            if r['kind']=='deploy' and r.get('S1'):
                s=r['input'];d=r['decision'];nn=r['nn_action']
                me=next(f for f in s['friends'] if f['name']==s['own']);alt=-float(me['p'][2])
                enemies=[(tuple(p),tuple(v)) for p,v in s['enemies']];strikers=d.get('strikers')
                before=d['q1']['applied_target'];limit=s3.escort_range_limit(alt)
                ge=s3.decide_escort(before,strikers,tuple(me['p']),enemies,5,is_escort_track,limit)
                d['e1']=dict(ge,nn_target=before,altitude=alt,limit=limit)
                gq=q2.decide(s['own'],ge['applied_target'],strikers,tuple(me['p']),tuple(me['v']),enemies,5,is_escort_track)
                d['q2']=dict(gq,nn_target=ge['applied_target']);r['applied_action']['target']=gq['applied_target']
                gs=s3.decide_hold(s['own'],nn['pitch'],strikers,d.get('mode'),d.get('intervenes'),alt,r['pitch_table'])
                d['s3']=dict(gs,nn_pitch=nn['pitch'],altitude=alt);r['applied_action']['pitch']=gs['applied_pitch']
                r['last_action_obs'][1]=r['pitch_table'][gs['applied_pitch']];applied+=gs['applied']
            out.append(r)
    finally:
        for k,v in old.items():setattr(s3,k,v)
    return out,applied


def set_s3_card(dest,card):
    (dest/'card.json').write_text(json.dumps(dict(card,variant='S3')))
    m=read(dest/'s1_probe_manifest.json')
    for v in m['modules'].values():
        if v['S1']:v['arm_flags']=dict(v['arm_flags'],ESCORT_RANGE_BY_ALTITUDE=True,STRIKER_HOLD_ALTITUDE_M=12000.0)
    (dest/'s1_probe_manifest.json').write_text(json.dumps(m))


def expect_violation(tmp,data,variant='S3'):
    (tmp/'card.json').write_text(json.dumps(dict(read(tmp/'card.json'),variant=variant)));write_stream(tmp,data)
    try:verify(tmp)
    except AssertionError:return True
    return False


def main():
    plan=read(Q2E/'plan.json');cards=[];per=[]
    for job in plan['jobs'][:3]:
        acc=read(Q2E/'accepted'/(job['id']+'.json'));root=Path(acc['output_root']);root=root if root.is_absolute() else Q2E/root
        for c in acc['checks']:
            if c['card']['block']=='G' and c['card']['variant']=='Q2':cards.append((c['card'],root/'matches'/c['card']['card_id']))
    counted={}
    for card,src in cards:n=convert(rows(src/'s1_legal.jsonl.xz'))[1];per.append(n);counted[card['card_id']]=n
    card,src=max(cards,key=lambda cs:counted[cs[0]['card_id']])
    tmp=Path(tempfile.mkdtemp())/'m';shutil.copytree(src,tmp)
    a=verify(tmp);assert a['status']=='passed' and a['rules']['s3_records']==0 and a['rules']['q2_records']==a['records'] and a['rules']['e1_records']==a['records'] and a['rules']['l1_records']==a['records'] and a['rules']['n1_records']==0
    assert a['rules']['s3_eligible_rows']>0 and a['max_pitch_applied_error']<5e-7
    data,n=convert(rows(tmp/'s1_legal.jsonl.xz'));assert n>0
    set_s3_card(tmp,card);write_stream(tmp,data)
    b=verify(tmp);r=b['rules']
    assert b['status']=='passed' and r['s3_applied']==n and r['s3_records']==b['records'] and r['s3_boundary']==0 and r['s3_invalid']==0 and r['e1_boundary']==0 and r['q2_boundary']==0,r
    assert r['s3_applied']==a['rules']['s3_eligible_rows']==r['s3_eligible_rows'] and len(r['s3_applied_altitudes_after_180s'])==r['s3_applied_after_180s']
    assert all(r[k]==a['rules'][k] for k in ('dual_extra','held','assigned_rows','w2_applied','w2_records','q1_applied','q1_records','l1_applied','l1_records'))
    checks={}
    checks['S3_records_checked_as_Q2']=expect_violation(tmp,data,'Q2')
    def mutate(fn):
        bad=json.loads(json.dumps(data));fn(bad);return expect_violation(tmp,bad)
    dep=lambda bad:[r for r in bad if r['kind']=='deploy' and r.get('S1')]
    def set_pitch(r,k):
        r['applied_action']['pitch']=k;r['decision']['s3'].update(applied=True,applied_pitch=k,reason='striker altitude hold',command_deg=0.);r['last_action_obs'][1]=r['pitch_table'][k]
    def not_intervening(bad):
        r=next(r for r in dep(bad) if r['decision']['s3']['reason']=='S1 not intervening');set_pitch(r,(r['nn_action']['pitch']+1)%9)
    def support(bad):
        r=next(r for r in dep(bad) if r['decision']['s3']['reason']=='not a striker');set_pitch(r,(r['nn_action']['pitch']+1)%9)
    def altitude(bad):
        r=next(r for r in dep(bad) if r['decision']['s3']['applied']);r['decision']['s3']['altitude']+=1.0
    def stale(bad):
        r=next(r for r in dep(bad) if r['decision']['s3']['applied'] and r['decision']['s3']['applied_pitch']!=r['nn_action']['pitch']);r['last_action_obs'][1]=r['pitch_table'][r['nn_action']['pitch']]
    def s3_missing(bad):
        del next(r for r in dep(bad) if r['decision']['s3']['applied'])['decision']['s3']
    def nn_pitch(bad):
        r=next(r for r in dep(bad) if r['decision']['s3']['applied']);r['decision']['s3']['nn_pitch']=(r['decision']['s3']['nn_pitch']+1)%9
    def other_pitch(bad):
        r=next(r for r in dep(bad) if r['decision']['s3']['applied']);k=(r['decision']['s3']['applied_pitch']+1)%9;set_pitch(r,k);r['decision']['s3']['command_deg']=r['decision']['s3']['command_deg']
    def limit_altered(bad):
        r=next(r for r in dep(bad) if r['decision']['e1']['limit']==40000.);r['decision']['e1']['limit']=60000.
    def e1_altitude(bad):
        r=next(r for r in dep(bad) if r['decision']['e1'].get('altitude') is not None);r['decision']['e1']['altitude']+=1.0
    def e1_without_limit(bad):
        r=next(r for r in dep(bad));r['decision']['e1'].pop('limit');r['decision']['e1'].pop('altitude')
    def low_kept_40_60(bad):
        # 低空（上限40km）で、40〜60kmの護衛の航跡への target を0にせず残した記録（60kmで判断した記録）
        r=next(r for r in dep(bad) if r['decision']['e1']['applied'] and r['decision']['e1']['limit']==40000. and r['decision']['e1']['range']<=60000.)
        k=r['decision']['e1']['nn_target'];r['decision']['e1'].update(applied=False,applied_target=k,reason='escort within range')
        r['decision']['q2'].update(nn_target=k,applied_target=k,applied=False,closing=None,escort_track=True,reason='escort track' if r['input']['own'] in r['decision']['strikers'] else 'not a striker')
        r['applied_action']['target']=k
    for name,fn in (('pitch_changed_while_S1_not_intervening',not_intervening),('support_pitch_changed',support),('recorded_altitude_altered',altitude),('deploy_pitch_stale',stale),
                    ('s3_record_missing',s3_missing),('s3_nn_pitch_altered',nn_pitch),('pitch_changed_to_other_entry',other_pitch),('e1_limit_altered',limit_altered),
                    ('e1_altitude_altered',e1_altitude),('e1_record_without_altitude_limit',e1_without_limit),('low_altitude_escort_40_60km_kept',low_kept_40_60)):
        try:checks[name]=mutate(fn)
        except StopIteration:
            checks[name]='no such row in the checked matches'
            for c2,src2 in sorted(cards,key=lambda cs:-counted[cs[0]['card_id']])[1:]:
                tmp2=Path(tempfile.mkdtemp())/'m';shutil.copytree(src2,tmp2);d2,_=convert(rows(tmp2/'s1_legal.jsonl.xz'))
                set_s3_card(tmp2,c2);write_stream(tmp2,d2);assert verify(tmp2)['status']=='passed'
                bad=json.loads(json.dumps(d2))
                try:fn(bad)
                except StopIteration:continue
                checks[name]=expect_violation(tmp2,bad);break
    # 定数を変えた記録：判断（applied・pitch・target）が本来の規則と分かれる試合を探して検査に通す
    flags=lambda d:[(r['decision']['s3']['applied'],r['applied_action']['pitch'],r['applied_action']['target'],r['decision']['e1']['limit']) for r in d if r['kind']=='deploy' and r.get('S1')]
    for label,kw in (('hold_11000m_record',dict(HOLD_ALTITUDE_M=11000.)),('hold_13000m_record',dict(HOLD_ALTITUDE_M=13000.)),('small_band_500m_record',dict(BAND_SMALL_M=500.)),
                     ('large_band_1000m_record',dict(BAND_LARGE_M=1000.)),('high_limit_from_0m_record',dict(HIGH_ALTITUDE_M=0.)),('high_limit_from_2000m_record',dict(HIGH_ALTITUDE_M=2000.))):
        checks[label]='no match where the decision differs'
        for c2,src2 in sorted(cards,key=lambda cs:-counted[cs[0]['card_id']]):
            raw=rows(src2/'s1_legal.jsonl.xz');good,_=convert(raw);other,_=convert(raw,**kw)
            if flags(good)==flags(other):continue
            tmp2=Path(tempfile.mkdtemp())/'m';shutil.copytree(src2,tmp2);set_s3_card(tmp2,c2)
            write_stream(tmp2,good);assert verify(tmp2)['status']=='passed'
            checks[label]=expect_violation(tmp2,other);break
    write_stream(tmp,data);set_s3_card(tmp,card)
    assert all(v is True for v in checks.values()),checks
    print(json.dumps(dict(status='passed',source_match=card['card_id'],rows=a['records'],
               converted={k:r[k] for k in ('s3_records','s3_applied','s3_changed','s3_not_striker','s3_not_intervening','s3_eligible_rows','s3_applied_after_180s','s3_altitude_median_after_180s',
                                           'e1_records','e1_applied','e1_high_limit_rows','e1_kept_beyond_40km','q2_applied','s3_boundary','e1_boundary','q2_boundary')},
               violations_rejected=checks,counterfactual_s3_rows_per_Q2_match=dict(matches=len(per),mean=sum(per)/len(per),min=min(per),max=max(per))),indent=1))


if __name__=='__main__':main()
