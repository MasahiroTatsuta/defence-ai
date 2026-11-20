"""Notebook内の検査（helpers/s1_check.py → w1_verify.check_match）を、P1探索で実際に記録されたP1の試合（Gブロック）で手元実行する。
(1) P1の記録をそのまま土台P1として検査 → 合格（W1の記録が無い）
(2) 同じ記録をW1の形へ変換（各行の合法入力に w1_reference.decide を当て、突破役で残り2発以下・護衛でない航跡を指す行は target を0に）→ 合格
(3) 変換した記録の1行だけ規則に反する差し替え（護衛の航跡で止める・支援機で止める・残り3発で止める・止め漏れ・記録と行動の食い違い・P1の後の値と違う記録）→ 不合格
あわせて、P1の実記録に規則を当てたときの差し替え行数（W1の1試合あたりの見込み）を数える。性能やnative互換性の証拠ではない。"""
import hashlib,json,lzma,shutil,sys,tempfile
from pathlib import Path
from common import HERE,ROOT,read
sys.path.insert(0,str(HERE/'helpers'))
import w1_reference as w1
import verify_reference as vr
from s1_reference import is_escort_track
from s1_check import verify
P1E=ROOT/'experiments/2026-11-19_p1-exploration'


def rows(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def write_stream(dest,data):
    raw=b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in data)
    with lzma.open(dest/'s1_legal.jsonl.xz','wb') as f:f.write(raw)
    m=read(dest/'s1_probe_manifest.json');h=hashlib.sha256()
    for line in raw.splitlines(keepends=True):h.update(line)
    m['stream'].update(uncompressed_sha256=h.hexdigest(),uncompressed_bytes=len(raw),rows=len(data))
    (dest/'s1_probe_manifest.json').write_text(json.dumps(m))


def to_w1(data):
    out=[];n=0
    for r in data:
        r=json.loads(json.dumps(r));d=r['decision'];s=r['input'];before=d['p1']['applied_target']
        me=next(f for f in s['friends'] if f['name']==s['own'])
        got=w1.decide(s['own'],before,d.get('strikers'),me['ammo'],s['enemies'],vr.MAX_ENEMY,is_escort_track)
        d['w1']=dict(got,nn_target=before);r['applied_action']['target']=got['applied_target'];n+=got['applied'];out.append(r)
    return out,n


def expect_violation(tmp,data):
    write_stream(tmp,data)
    try:verify(tmp)
    except AssertionError:return True
    return False


def main():
    plan=read(P1E/'plan.json');cards=[];per=[]
    for job in plan['jobs'][:3]:
        acc=read(P1E/'accepted'/(job['id']+'.json'))
        for c in acc['checks']:
            if c['card']['block']=='G' and c['card']['variant']=='P1':cards.append((c['card'],Path(acc['output_root'])/'matches'/c['card']['card_id']))
    for card,src in cards:per.append(to_w1(rows(src/'s1_legal.jsonl.xz'))[1])
    # 差し替えのある試合を検査の素材にする
    card,src=next((c,s) for (c,s),n in zip(cards,per) if n>=3)
    tmp=Path(tempfile.mkdtemp())/'m';shutil.copytree(src,tmp)
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='P1')))
    a=verify(tmp);assert a['status']=='passed' and a['P1_rules']['w1_records']==0 and a['P1_rules']['p1_records']==a['records']
    data,n=to_w1(rows(tmp/'s1_legal.jsonl.xz'));assert n>0
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='W1')));write_stream(tmp,data)
    b=verify(tmp);assert b['status']=='passed' and b['P1_rules']['held']==n and b['P1_rules']['w1_records']==b['records'] and b['P1_rules']['w1_boundary']==0 and b['P1_rules']['engaged']==a['P1_rules']['engaged']
    # 土台P1の検査にW1の記録があれば不合格
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='P1')));assert expect_violation(tmp,data)
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='W1')))
    def first(pred):return next(i for i,r in enumerate(data) if pred(r))
    def striker(r):return r['decision'].get('strikers') and r['input']['own'] in r['decision']['strikers']
    def ammo(r):return next(f for f in r['input']['friends'] if f['name']==r['input']['own'])['ammo']
    checks={}
    # 止め漏れ：規則では止める行で、記録も行動も止めなかった
    bad=json.loads(json.dumps(data));i=first(lambda r:r['decision']['w1']['applied'])
    w=bad[i]['decision']['w1'];w.update(applied=False,applied_target=w['nn_target'],escort_track=None,reason='ammo above reserve');bad[i]['applied_action']['target']=w['nn_target']
    checks['missed_hold']=expect_violation(tmp,bad)
    # 記録と行動の食い違い
    bad=json.loads(json.dumps(data));i=first(lambda r:r['decision']['w1']['applied']);bad[i]['applied_action']['target']=bad[i]['decision']['w1']['nn_target']
    checks['record_action_mismatch']=expect_violation(tmp,bad)
    # 支援機で止める（記録も書き換え）
    bad=json.loads(json.dumps(data));i=first(lambda r:not striker(r) and r['decision']['p1']['applied_target']>0)
    bad[i]['decision']['w1'].update(applied=True,applied_target=0,escort_track=False,reason='hold fire for the escort');bad[i]['applied_action']['target']=0
    checks['hold_on_support']=expect_violation(tmp,bad)
    # 残り3発以上の突破役で止める
    try:
        bad=json.loads(json.dumps(data));i=first(lambda r:striker(r) and ammo(r)>2 and r['decision']['p1']['applied_target']>0)
        bad[i]['decision']['w1'].update(applied=True,applied_target=0,escort_track=False,reason='hold fire for the escort');bad[i]['applied_action']['target']=0
        checks['hold_above_reserve']=expect_violation(tmp,bad)
    except StopIteration:checks['hold_above_reserve']='no such row'
    # 記録の nn_target がP1の後の値と違う
    bad=json.loads(json.dumps(data));i=first(lambda r:r['decision']['p1']['applied_target']>0);bad[i]['decision']['w1']['nn_target']+=1
    checks['nn_target_not_after_P1']=expect_violation(tmp,bad)
    # 護衛の航跡で止める：行の航跡一覧に護衛を入れ、残り1発の突破役がそれを指しているのに止めた
    bad=json.loads(json.dumps(data));i=first(lambda r:r['decision']['w1']['applied']);r=bad[i];k=r['decision']['w1']['nn_target']-1
    r['input']['enemies'][k]=[[125000.,0.,-10000.],[0.,250.,0.]]
    checks['hold_on_escort']=expect_violation(tmp,bad)
    # pitch を変える
    bad=json.loads(json.dumps(data));i=first(lambda r:r['decision']['w1']['applied']);bad[i]['applied_action']['pitch']=(bad[i]['nn_action']['pitch']+1)%9
    checks['pitch_changed']=expect_violation(tmp,bad)
    write_stream(tmp,data)
    assert all(v is True for v in checks.values() if v!='no such row'),checks
    print(dict(status='passed',source_match=card['card_id'],rows=a['records'],P1_baseline=a['P1_rules'],converted=b['P1_rules'],violations_rejected=checks,
               counterfactual_held_rows_per_P1_match=dict(matches=len(per),mean=sum(per)/len(per),min=min(per),max=max(per),zero=sum(x==0 for x in per))))


if __name__=='__main__':main()
