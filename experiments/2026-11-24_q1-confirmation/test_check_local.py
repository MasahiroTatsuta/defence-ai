"""Notebook内の検査（helpers/s1_check.py → q1_verify.check_match → w2_verify.check_match(·,'W2') → …）を、W2探索で実際に記録されたW2の試合（Gブロック）で手元実行する。
(1) W2の記録をそのまま土台W2として検査 → 合格（Q1の記録0）
(2) 同じ記録をQ1の形へ変換（各行の合法入力に q1_reference.decide を当て、差し替えの行は target を0にする）→ 合格、q1_applied が一致
(3) 違反：Q1の記録をW2として検査・突破役の差し替え・護衛の航跡での差し替え・接近300m/s以上の航跡での差し替え・記録のnn_targetの改変・記録の接近速度の改変・閾値450で作った記録・W2の記録の欠落 → 不合格
あわせて、W2の実記録にQ1の規則を当てたときの差し替えの行数（Q1の1試合あたりの見込み）を数える。性能やnative互換性の証拠ではない。"""
import hashlib,json,lzma,shutil,sys,tempfile
from pathlib import Path
from common import HERE,ROOT,read
sys.path.insert(0,str(HERE/'helpers'))
import q1_reference as q1
from s1_reference import is_escort_track
from s1_check import verify
W2E=ROOT/'experiments/2026-11-23_w2-exploration'
def rows(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def write_stream(dest,data):
    raw=b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in data)
    with lzma.open(dest/'s1_legal.jsonl.xz','wb') as f:f.write(raw)
    m=read(dest/'s1_probe_manifest.json');h=hashlib.sha256()
    for line in raw.splitlines(keepends=True):h.update(line)
    m['stream'].update(uncompressed_sha256=h.hexdigest(),uncompressed_bytes=len(raw),rows=len(data))
    (dest/'s1_probe_manifest.json').write_text(json.dumps(m))


def convert(data,threshold=None):
    """各行を、Q1の接近速度の規律（閾値 threshold、既定は q1.CLOSING_MIN_MPS）で作り直す。turn・pitch はW2の記録のまま。"""
    out=[];applied=0;old=q1.CLOSING_MIN_MPS
    if threshold is not None:q1.CLOSING_MIN_MPS=threshold
    try:
        for r in data:
            r=json.loads(json.dumps(r));s=r['input'];d=r['decision']
            me=next(f for f in s['friends'] if f['name']==s['own']);before=d['w2']['applied_target']
            got=q1.decide(s['own'],before,d.get('strikers'),tuple(me['p']),tuple(me['v']),s['enemies'],5,is_escort_track)
            d['q1']=dict(got,nn_target=before);r['applied_action']['target']=got['applied_target'];applied+=got['applied'];out.append(r)
    finally:q1.CLOSING_MIN_MPS=old
    return out,applied


def expect_violation(tmp,data,variant='Q1'):
    (tmp/'card.json').write_text(json.dumps(dict(read(tmp/'card.json'),variant=variant)));write_stream(tmp,data)
    try:verify(tmp)
    except AssertionError:return True
    return False


def main():
    plan=read(W2E/'plan.json');cards=[];per=[]
    for job in plan['jobs'][:3]:
        acc=read(W2E/'accepted'/(job['id']+'.json'));root=Path(acc['output_root']);root=root if root.is_absolute() else W2E/root
        for c in acc['checks']:
            if c['card']['block']=='G' and c['card']['variant']=='W2':cards.append((c['card'],root/'matches'/c['card']['card_id']))
    for card,src in cards:per.append(convert(rows(src/'s1_legal.jsonl.xz'))[1])
    card,src=max(cards,key=lambda cs:convert(rows(cs[1]/'s1_legal.jsonl.xz'))[1])
    tmp=Path(tempfile.mkdtemp())/'m';shutil.copytree(src,tmp)
    a=verify(tmp);assert a['status']=='passed' and a['rules']['q1_records']==0 and a['rules']['w2_records']==a['records'] and a['rules']['n1_records']==0
    data,n=convert(rows(tmp/'s1_legal.jsonl.xz'));assert n>0
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='Q1')));write_stream(tmp,data)
    b=verify(tmp);assert b['status']=='passed' and b['rules']['q1_applied']==n and b['rules']['q1_records']==b['records'] and b['rules']['q1_boundary']==0 and b['rules']['q1_invalid']==0,b['rules']
    assert all(b['rules'][k]==a['rules'][k] for k in ('dual_extra','held','assigned_rows','w2_applied','w2_records'))
    checks={}
    checks['Q1_records_checked_as_W2']=expect_violation(tmp,data,'W2')
    def mutate(fn):
        bad=json.loads(json.dumps(data));fn(bad);return expect_violation(tmp,bad)
    def hold(r):
        r['decision']['q1'].update(applied=True,applied_target=0,escort_track=False,reason='hold fire on a slow-closing track');r['applied_action']['target']=0
    def striker(bad):
        hold(next(r for r in bad if r['decision']['strikers'] and r['input']['own'] in r['decision']['strikers'] and r['decision']['q1']['nn_target']>0))
    def escort(bad):
        hold(next(r for r in bad if r['decision']['q1']['reason']=='escort track'))
    def fast(bad):
        hold(next(r for r in bad if r['decision']['q1']['reason']=='closing fast enough'))
    def nn_altered(bad):
        r=next(r for r in bad if r['decision']['q1']['applied']);r['decision']['q1']['nn_target']=0
    def closing_altered(bad):
        r=next(r for r in bad if r['decision']['q1']['applied']);r['decision']['q1']['closing']+=1.0
    def w2_missing(bad):
        del next(r for r in bad if r['decision']['q1']['applied'])['decision']['w2']
    for name,fn in (('striker_hold',striker),('escort_track_hold',escort),('fast_closing_hold',fast),('q1_nn_target_altered',nn_altered),
                    ('q1_closing_altered',closing_altered),('w2_record_missing',w2_missing)):
        try:checks[name]=mutate(fn)
        except StopIteration:checks[name]='no such row in this match'
    r450,_=convert(rows(src/'s1_legal.jsonl.xz'),450.)
    checks['threshold_450_record']=expect_violation(tmp,r450)
    write_stream(tmp,data);(tmp/'card.json').write_text(json.dumps(dict(card,variant='Q1')))
    assert all(v is True for v in checks.values()),checks
    print(dict(status='passed',source_match=card['card_id'],rows=a['records'],W2_baseline={k:a['rules'][k] for k in ('q1_records','w2_records','w2_applied','dual_extra','held','assigned_rows')},
               converted={k:b['rules'][k] for k in ('q1_records','q1_applied','q1_under_own_MWS','q1_assigned_applied','q1_opening_applied','q1_escort_kept','q1_fast_kept','q1_after_w2_hold','support_target_rows','q1_boundary')},
               violations_rejected=checks,counterfactual_q1_rows_per_W2_match=dict(matches=len(per),mean=sum(per)/len(per),min=min(per),max=max(per))))


if __name__=='__main__':main()
