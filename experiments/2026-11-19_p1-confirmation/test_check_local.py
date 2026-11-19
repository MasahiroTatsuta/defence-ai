"""Notebook内の検査（helpers/s1_check.py → verify_reference.check_match）を、F1探索で実際に記録されたS1aの試合（Gブロック）で手元実行する。
(1) S1aの記録をそのまま基準S1aとして検査 → 合格（targetを一度も変えていない）
(2) 同じ記録をP1の形へ変換（各行の合法入力に p1_reference.decide を当て、担当の行は target と turn を差し替える）→ 合格
(3) 変換した記録の1行だけ規則に反する差し替え（突破役・侵入航跡のない行・方位違い・差し替え漏れ等）を入れる → 不合格
(4) 境界の扱い：参照と食い違う記録は、閾値・同点の丸め範囲の行でなければ不合格
あわせて、S1aの実記録に規則を当てたときの付け替え回数（P1の1試合あたりの見込み）を数える。性能やnative互換性の証拠ではない。"""
import hashlib,json,lzma,shutil,sys,tempfile
from pathlib import Path
from common import HERE,ROOT,read
sys.path.insert(0,str(HERE/'helpers'))
import p1_reference as p1
import verify_reference as vr
from s1_check import verify,nearest
import math
F1E=ROOT/'experiments/2026-11-18_f1-exploration'


def rows(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def write_stream(dest,data):
    raw=b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in data)
    with lzma.open(dest/'s1_legal.jsonl.xz','wb') as f:f.write(raw)
    m=read(dest/'s1_probe_manifest.json');h=hashlib.sha256()
    for line in raw.splitlines(keepends=True):h.update(line)
    m['stream'].update(uncompressed_sha256=h.hexdigest(),uncompressed_bytes=len(raw),rows=len(data))
    (dest/'s1_probe_manifest.json').write_text(json.dumps(m))


def to_p1(data):
    """各行の合法入力に p1_reference.decide を当てる。担当の行は target を変え、turn を記録した基底で機体基準へ変換して差し替え、
    turnから決まる記録（直前の行動の方位・dstDir）も同じ式で作り直す（Notebook内の検査がそのまま通る形）。"""
    out=[];n=0;turned=0
    for r in data:
        r=json.loads(json.dumps(r));nn=r['nn_action'];s=r['input'];d=r['decision']
        got=p1.decide(s['own'],nn['target'],[(f['name'],f['p']) for f in s['friends']],s['escort']['p'],s['enemies'],d.get('strikers'),vr.MAX_ENEMY,s['own_mws'])
        rec=dict(got,nn_target=nn['target'],nn_turn=nn['turn'],applied_turn=r['applied_action']['turn'])
        if got['applied']:
            b=got['bearing'];w=[math.cos(b)*x+math.sin(b)*y for x,y in zip(*r['team_basis'])]
            body=math.atan2(sum(x*y for x,y in zip(w,r['body_basis'][1])),sum(x*y for x,y in zip(w,r['body_basis'][0])))
            t=nearest(r['turn_table'],body,nn['turn']);rec.update(body_relative_bearing=body,applied_turn=t)
            r['applied_action']['turn']=t;d['applied_turn']=t;turned+=t!=nn['turn']
            delta=r['turn_table'][t];dirn=[math.cos(delta)*x+math.sin(delta)*y for x,y in zip(*r['body_basis'])];az=math.atan2(dirn[1],dirn[0])
            r['last_action_obs'][0]=az;r['dstDir']=[math.cos(az),math.sin(az),r['dstDir'][2]]
        d['p1']=rec;r['applied_action']['target']=got['applied_target'];n+=got['applied'];out.append(r)
    return out,n,turned


def expect_violation(tmp,data):
    write_stream(tmp,data)
    try:verify(tmp)
    except AssertionError:return True
    return False


def main():
    plan=read(F1E/'plan.json');cards=[];per=[]
    for job in plan['jobs'][:3]:
        acc=read(F1E/'accepted'/(job['id']+'.json'))
        for c in acc['checks']:
            if c['card']['block']=='G' and c['card']['variant']=='S1a':cards.append((c['card'],Path(acc['output_root'])/'matches'/c['card']['card_id']))
    for card,src in cards:   # 見込み：S1aの実記録に規則を当てた付け替え回数
        per.append(to_p1(rows(src/'s1_legal.jsonl.xz'))[1:])
    card,src=cards[0];tmp=Path(tempfile.mkdtemp())/'m';shutil.copytree(src,tmp)
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='S1a')))
    a=verify(tmp);assert a['status']=='passed' and a['P1_rules']['rows']==a['records'] and a['P1_rules']['p1_records']==0
    data,n,turned=to_p1(rows(tmp/'s1_legal.jsonl.xz'));assert n>0 and turned>0
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='P1')));write_stream(tmp,data)
    b=verify(tmp);assert b['status']=='passed' and b['P1_rules']['engaged']==n and b['P1_rules']['turned']==turned and b['P1_rules']['p1_records']==b['records'] and b['P1_rules']['boundary']==0
    # 突破役の行で target を変える
    bad=json.loads(json.dumps(data));i=next(i for i,r in enumerate(bad) if r['decision'].get('strikers') and r['input']['own'] in r['decision']['strikers'] and r['input']['enemies'] and r['nn_action']['target']!=1)
    bad[i]['applied_action']['target']=1;bad[i]['decision']['p1'].update(applied_target=1)
    assert expect_violation(tmp,bad)
    # 侵入航跡のない支援機の行で担当にする（記録も書き換えた場合）
    bad=json.loads(json.dumps(data));i=next(i for i,r in enumerate(bad) if r['decision']['p1']['reason']=='no incoming track' and r['input']['enemies'] and r['nn_action']['target']!=1)
    bad[i]['applied_action']['target']=1;bad[i]['decision']['p1'].update(applied=True,applied_target=1,track_index=0,bearing=0.0,body_relative_bearing=0.0,reason='engage the assigned incoming track')
    assert expect_violation(tmp,bad)
    # 担当なのに差し替えなかった
    bad=json.loads(json.dumps(data));i=next(i for i,r in enumerate(bad) if r['decision']['p1']['applied'])
    p=bad[i]['decision']['p1'];bad[i]['applied_action']['target']=p['nn_target'];p.update(applied=False,applied_target=p['nn_target'],track_index=None,bearing=None,reason='no incoming track')
    assert expect_violation(tmp,bad)
    # 担当の turn が見越し点の方位と合わない
    bad=json.loads(json.dumps(data));i=next(i for i,r in enumerate(bad) if r['decision']['p1']['applied'])
    bad[i]['decision']['p1']['bearing']+=0.5
    assert expect_violation(tmp,bad)
    # 記録と実際の行動の食い違い
    bad=json.loads(json.dumps(data));i=next(i for i,r in enumerate(bad) if r['decision']['p1']['applied'] and r['decision']['p1']['applied_target']!=r['nn_action']['target'])
    bad[i]['applied_action']['target']=bad[i]['nn_action']['target']
    assert expect_violation(tmp,bad)
    # 支援機のturnを担当でないのに変える
    bad=json.loads(json.dumps(data));i=next(i for i,r in enumerate(bad) if r['decision']['p1']['reason']=='no incoming track' and not r['decision']['intervenes'])
    bad[i]['applied_action']['turn']=(bad[i]['nn_action']['turn']+1)%11
    assert expect_violation(tmp,bad)
    # 境界：x がちょうど0の航跡（丸め範囲）は食い違っても受け入れ、遠い値は受け入れない
    row=data[0];E=[[[0.0,0.0,-3000.0],[400.0,0.0,0.0]]]
    fr=[('A',[10000.0,0.0,0.0])]
    assert vr.near_boundary(fr,['S'],[-100000.0,0.0,0.0],[[[0.0,0.0,0.0],[-400.0,0.0,0.0]]]) and not vr.near_boundary(fr,['S'],[-100000.0,0.0,0.0],[[[-5000.0,0.0,0.0],[-400.0,0.0,0.0]]])
    write_stream(tmp,data)
    print(dict(status='passed',source_match=card['card_id'],rows=a['records'],S1a_baseline=a['P1_rules'],converted=b['P1_rules'],
               counterfactual_engaged_rows_per_S1a_match=dict(matches=len(per),mean=sum(x[0] for x in per)/len(per),turned_mean=sum(x[1] for x in per)/len(per),min=min(x[0] for x in per),max=max(x[0] for x in per))))


if __name__=='__main__':main()
