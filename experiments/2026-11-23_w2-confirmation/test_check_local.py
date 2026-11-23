"""Notebook内の検査（helpers/s1_check.py → w2_verify.check_match → n1_verify.check_match(·,'D2') → w1_verify.check_match(·,'D2')）を、D2探索で実際に記録されたD2の試合（Gブロック）で手元実行する。
(1) D2の記録をそのまま土台D2として検査 → 合格（W2の記録0・N1の記録0）
(2) 同じ記録をW2の形へ変換（各行の合法入力に w2_reference.decide を当て、温存の行は target を0にする）→ 合格、w2_applied が一致
(3) 違反：W2の記録をD2として検査・突破役の温存・D2担当の支援機の温存・残弾3発での温存・護衛の航跡での温存・侵入航跡での温存・記録のnn_targetの改変・温存3発で作った記録 → 不合格
あわせて、D2の実記録にW2の規則を当てたときの温存の行数（W2の1試合あたりの見込み）を数える。性能やnative互換性の証拠ではない。"""
import hashlib,json,lzma,shutil,sys,tempfile
from pathlib import Path
from common import HERE,ROOT,read
sys.path.insert(0,str(HERE/'helpers'))
import w2_reference as w2
import d2_reference as d2
from s1_reference import is_escort_track
from s1_check import verify
D2E=ROOT/'experiments/2026-11-21_d2-exploration'
def rows(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def write_stream(dest,data):
    raw=b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in data)
    with lzma.open(dest/'s1_legal.jsonl.xz','wb') as f:f.write(raw)
    m=read(dest/'s1_probe_manifest.json');h=hashlib.sha256()
    for line in raw.splitlines(keepends=True):h.update(line)
    m['stream'].update(uncompressed_sha256=h.hexdigest(),uncompressed_bytes=len(raw),rows=len(data))
    (dest/'s1_probe_manifest.json').write_text(json.dumps(m))


def convert(data,reserve=None):
    """各行を、W2の支援機の弾温存（温存の発数 reserve、既定は w2.RESERVE）で作り直す。turn・pitch はD2の記録のまま。"""
    out=[];applied=0;old=w2.RESERVE
    if reserve is not None:w2.RESERVE=reserve
    try:
        for r in data:
            r=json.loads(json.dumps(r));s=r['input'];d=r['decision']
            me=next(f for f in s['friends'] if f['name']==s['own']);before=d['w1']['applied_target']
            assigned=None if str(d['p1'].get('reason')).startswith('invalid') else bool(d['p1']['applied'])
            got=w2.decide(s['own'],before,d.get('strikers'),assigned,me['ammo'],s['enemies'],5,s['escort']['p'],is_escort_track,d2.incoming)
            d['w2']=dict(got,nn_target=before);r['applied_action']['target']=got['applied_target'];applied+=got['applied'];out.append(r)
    finally:w2.RESERVE=old
    return out,applied


def expect_violation(tmp,data,variant='W2'):
    (tmp/'card.json').write_text(json.dumps(dict(read(tmp/'card.json'),variant=variant)));write_stream(tmp,data)
    try:verify(tmp)
    except AssertionError:return True
    return False


def main():
    plan=read(D2E/'plan.json');cards=[];per=[]
    for job in plan['jobs'][:3]:
        acc=read(D2E/'accepted'/(job['id']+'.json'));root=Path(acc['output_root']);root=root if root.is_absolute() else D2E/root
        for c in acc['checks']:
            if c['card']['block']=='G' and c['card']['variant']=='D2':cards.append((c['card'],root/'matches'/c['card']['card_id']))
    for card,src in cards:per.append(convert(rows(src/'s1_legal.jsonl.xz'))[1])
    # 温存の行が十分ある試合で検査する（違反の作り方に、各種の行が要る）
    card,src=max(zip([c for c,_ in cards],[s for _,s in cards]),key=lambda cs:convert(rows(cs[1]/'s1_legal.jsonl.xz'))[1])
    tmp=Path(tempfile.mkdtemp())/'m';shutil.copytree(src,tmp)
    a=verify(tmp);assert a['status']=='passed' and a['rules']['w2_records']==0 and a['rules']['n1_records']==0 and a['rules']['w1_records']==a['records']
    data,n=convert(rows(tmp/'s1_legal.jsonl.xz'));assert n>0
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='W2')));write_stream(tmp,data)
    b=verify(tmp);assert b['status']=='passed' and b['rules']['w2_applied']==n and b['rules']['w2_records']==b['records'] and b['rules']['w2_boundary']==0 and b['rules']['w2_invalid']==0,b['rules']
    assert b['rules']['dual_extra']==a['rules']['dual_extra'] and b['rules']['held']==a['rules']['held'] and b['rules']['assigned_rows']==a['rules']['assigned_rows']
    checks={}
    checks['W2_records_checked_as_D2']=expect_violation(tmp,data,'D2')
    def mutate(fn):
        bad=json.loads(json.dumps(data));fn(bad);return expect_violation(tmp,bad)
    def hold(r):
        r['decision']['w2'].update(applied=True,applied_target=0,escort_track=False,incoming_track=False,reason='hold fire for incoming tracks and the escort');r['applied_action']['target']=0
    def own_ammo(r):return next(f for f in r['input']['friends'] if f['name']==r['input']['own'])['ammo']
    def track(r):return r['input']['enemies'][r['decision']['w2']['nn_target']-1]
    def striker(bad):
        # 突破役は残り2発以下ならW1が護衛以外への target を既に0にしているので、残弾によらず target がある突破役の行で温存を偽装する
        hold(next(r for r in bad if r['decision']['strikers'] and r['input']['own'] in r['decision']['strikers'] and r['decision']['w2']['nn_target']>0))
    def assigned(bad):
        hold(next(r for r in bad if r['decision']['p1']['applied'] and own_ammo(r)<=2))
    def ammo3(bad):
        hold(next(r for r in bad if r['decision']['strikers'] and r['input']['own'] not in r['decision']['strikers'] and not r['decision']['p1']['applied'] and own_ammo(r)==3 and 0<r['decision']['w2']['nn_target']<=len(r['input']['enemies'])))
    def escort(bad):
        hold(next(r for r in bad if r['decision']['w2']['reason']=='escort track'))
    def incoming(bad):
        hold(next(r for r in bad if r['decision']['w2']['reason']=='incoming track'))
    def nn_altered(bad):
        r=next(r for r in bad if r['decision']['w2']['applied']);r['decision']['w2']['nn_target']=0
    for name,fn in (('striker_hold',striker),('D2_assigned_hold',assigned),('hold_with_3_missiles',ammo3),('escort_track_hold',escort),('incoming_track_hold',incoming),('w2_nn_target_altered',nn_altered)):
        try:checks[name]=mutate(fn)
        except StopIteration:checks[name]='no such row in this match'
    r3,_=convert(rows(src/'s1_legal.jsonl.xz'),3)
    checks['reserve_3_record']=expect_violation(tmp,r3)
    write_stream(tmp,data);(tmp/'card.json').write_text(json.dumps(dict(card,variant='W2')))
    assert all(v is True for v in checks.values()),checks
    print(dict(status='passed',source_match=card['card_id'],rows=a['records'],D2_baseline={k:a['rules'][k] for k in ('w2_records','n1_records','dual_extra','held','assigned_rows','assigned_zero_ammo_rows')},
               converted={k:b['rules'][k] for k in ('w2_records','w2_applied','w2_under_own_MWS','w2_escort_kept','w2_incoming_kept','w2_assigned_kept','w2_boundary')},violations_rejected=checks,
               counterfactual_hold_rows_per_D2_match=dict(matches=len(per),mean=sum(per)/len(per),min=min(per),max=max(per))))


if __name__=='__main__':main()
