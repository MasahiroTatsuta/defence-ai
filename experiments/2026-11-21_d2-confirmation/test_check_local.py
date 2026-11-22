"""Notebook内の検査（helpers/s1_check.py → w1_verify.check_match）を、W1探索で実際に記録されたW1の試合（Gブロック）で手元実行する。
(1) W1の記録をそのまま土台W1として検査 → 合格（D2で増える担当0）
(2) 同じ記録をD2の形へ変換（各行の合法入力に d2_reference.decide を当て、担当の行は target と turn を差し替え、その上にW1の弾温存を当て直す）→ 合格、dual_extraが一致
(3) 違反：D2の記録をW1として検査（担当が多すぎる）・D2の2機目を担当しなかった・3機目を担当にした・turnの不一致 → 不合格
あわせて、W1の実記録にD2の規則を当てたときの増える担当の行数（D2の1試合あたりの見込み）を数える。性能やnative互換性の証拠ではない。"""
import hashlib,json,lzma,math,shutil,sys,tempfile
from pathlib import Path
from common import HERE,ROOT,read
sys.path.insert(0,str(HERE/'helpers'))
import w1_reference as w1
import d2_reference as d2
import p1_reference as p1
import verify_reference as vr
from s1_reference import is_escort_track
from s1_check import verify,nearest
W1E=ROOT/'experiments/2026-11-20_w1-exploration'


def rows(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def write_stream(dest,data):
    raw=b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in data)
    with lzma.open(dest/'s1_legal.jsonl.xz','wb') as f:f.write(raw)
    m=read(dest/'s1_probe_manifest.json');h=hashlib.sha256()
    for line in raw.splitlines(keepends=True):h.update(line)
    m['stream'].update(uncompressed_sha256=h.hexdigest(),uncompressed_bytes=len(raw),rows=len(data))
    (dest/'s1_probe_manifest.json').write_text(json.dumps(m))


def convert(data,decider):
    """各行を、担当の決め方 decider（p1.decide か d2.decide）とW1の弾温存で作り直す。S1の突破役のturnはそのまま。"""
    out=[];extra=0
    for r in data:
        r=json.loads(json.dumps(r));nn=r['nn_action'];s=r['input'];d=r['decision']
        got=decider(s['own'],nn['target'],[(f['name'],f['p']) for f in s['friends']],s['escort']['p'],s['enemies'],d.get('strikers'),vr.MAX_ENEMY,s['own_mws'])
        base=p1.decide(s['own'],nn['target'],[(f['name'],f['p']) for f in s['friends']],s['escort']['p'],s['enemies'],d.get('strikers'),vr.MAX_ENEMY,s['own_mws'])
        rec=dict(got,nn_target=nn['target'],nn_turn=nn['turn'])
        turn=nn['turn'] if not d['intervenes'] else d['applied_turn'] if not d['p1']['applied'] else r['applied_action']['turn']
        if d['intervenes']:turn=r['applied_action']['turn']
        elif got['applied']:
            b=got['bearing'];w=[math.cos(b)*x+math.sin(b)*y for x,y in zip(*r['team_basis'])]
            body=math.atan2(sum(x*y for x,y in zip(w,r['body_basis'][1])),sum(x*y for x,y in zip(w,r['body_basis'][0])))
            turn=nearest(r['turn_table'],body,nn['turn']);rec.update(body_relative_bearing=body)
        else:turn=nn['turn']
        rec['applied_turn']=turn;extra+=got['applied'] and not base['applied']
        if not d['intervenes'] and not s['own_mws']:
            delta=r['turn_table'][turn];dirn=[math.cos(delta)*x+math.sin(delta)*y for x,y in zip(*r['body_basis'])];az=math.atan2(dirn[1],dirn[0])
            r['last_action_obs'][0]=az;r['dstDir']=[math.cos(az),math.sin(az),r['dstDir'][2]]
        r['applied_action']['turn']=turn;d['applied_turn']=turn;d['p1']=rec
        me=next(f for f in s['friends'] if f['name']==s['own'])
        hold=w1.decide(s['own'],got['applied_target'],d.get('strikers'),me['ammo'],s['enemies'],vr.MAX_ENEMY,is_escort_track)
        d['w1']=dict(hold,nn_target=got['applied_target']);r['applied_action']['target']=hold['applied_target'];out.append(r)
    return out,extra


def expect_violation(tmp,data,variant='D2'):
    (tmp/'card.json').write_text(json.dumps(dict(read(tmp/'card.json'),variant=variant)));write_stream(tmp,data)
    try:verify(tmp)
    except AssertionError:return True
    return False


def main():
    plan=read(W1E/'plan.json');cards=[];per=[]
    for job in plan['jobs'][:3]:
        acc=read(W1E/'accepted'/(job['id']+'.json'))
        for c in acc['checks']:
            if c['card']['block']=='G' and c['card']['variant']=='W1':cards.append((c['card'],Path(acc['output_root'])/'matches'/c['card']['card_id']))
    for card,src in cards:per.append(convert(rows(src/'s1_legal.jsonl.xz'),d2.decide)[1])
    card,src=next((c,s) for (c,s),n in zip(cards,per) if n>=3)
    tmp=Path(tempfile.mkdtemp())/'m';shutil.copytree(src,tmp)
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='W1')))
    a=verify(tmp);assert a['status']=='passed' and a['rules']['dual_extra']==0 and a['rules']['w1_records']==a['records']
    data,n=convert(rows(tmp/'s1_legal.jsonl.xz'),d2.decide);assert n>0
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='D2')));write_stream(tmp,data)
    b=verify(tmp);assert b['status']=='passed' and b['rules']['dual_extra']==n and b['rules']['w1_records']==b['records'] and b['rules']['boundary']==0,b['rules']
    checks={}
    checks['D2_records_checked_as_W1']=expect_violation(tmp,data,'W1')
    # 2機目の担当をしなかった（W1の決め方で作った記録をD2として検査）
    w1data,_=convert(rows(src/'s1_legal.jsonl.xz'),p1.decide)
    checks['missed_second_assignee']=expect_violation(tmp,w1data,'D2')
    # 3機目を担当にした
    def d3(*args):
        d2.ASSIGNEES=3
        try:return d2.decide(*args)
        finally:d2.ASSIGNEES=2
    d3data,n3=convert(rows(src/'s1_legal.jsonl.xz'),d3)
    checks['third_assignee']=expect_violation(tmp,d3data,'D2') if d3data!=data else 'no third-assignee row in this match'
    # 担当のturnが見越し点と合わない
    bad=json.loads(json.dumps(data));i=next(i for i,r in enumerate(bad) if r['decision']['p1']['applied'] and not r['decision']['intervenes'])
    bad[i]['decision']['p1']['bearing']+=0.5
    checks['bearing_mismatch']=expect_violation(tmp,bad,'D2')
    write_stream(tmp,data);(tmp/'card.json').write_text(json.dumps(dict(card,variant='D2')))
    assert all(v is True for v in checks.values() if isinstance(v,bool)),checks
    print(dict(status='passed',source_match=card['card_id'],rows=a['records'],W1_baseline=a['rules'],converted=b['rules'],violations_rejected=checks,
               counterfactual_extra_rows_per_W1_match=dict(matches=len(per),mean=sum(per)/len(per),min=min(per),max=max(per),zero=sum(x==0 for x in per))))


if __name__=='__main__':main()
