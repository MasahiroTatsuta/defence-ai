"""PDのHost検査器（verify/pd_verify.py）の手元検査。新しい対戦0。
EVL探索の実記録（L2の腕のGブロックの試合）へ、この検査の中でPDを当てはめた写しを作り、pd_verify が受け入れること、改ざんを拒否することを確かめる。
- 自機の弾：同じ行のNNの入力 friend_missile（float32、自チーム座標）を発射時刻（時刻−飛翔時間）でまとめ、最初に見えた位置に最も近い味方を撃った機体とする
  （experiments/2026-12-05_guidance-mining と同じ）。撃った機体の行に、その時刻に生きている弾の [飛翔時間, 推定目標の位置] を並べる。
  発射済みの数は、その時刻までに見えた自機の弾の数、搭載の数はそれに残弾を足した数（写しの中で規則どおりになるように作る）。
- PDの判断は pd_reference.decide、turn は記録した基底（team_basis・body_basis）で機体の水平座標へ移し、turn 表の最も近い値（s1_check と同じ式）。
- 改ざん：適用の取り消し・窓の外の弾・推定目標のずれ・発射済みの数・pd の記録の欠け・NNの入力に無い弾・自機MWS・P1の介入・PD無しの turn の変更・
  invalid なのに turn を変える・突破役・記録の項目の追加・土台L2の違反（W1の target）を、それぞれ拒否する。
- 当てはめで数えたPDの行は、設計の仕組みの確認（1試合あたり5行以上）の見込みにする（NNの turn がそのまま続くと仮定した数）。
- NNの入力の読み方：pd_verify.nn_friend_missiles（Kaggle側の s1_check が使う）が、この検査の読み方（numpy なし、別に書いたもの）と全行で同じ値になること。
出力 verify_checks.json。"""
import base64,copy,glob,json,lzma,math,struct,sys
from collections import Counter,defaultdict
from pathlib import Path
from common import HERE,ROOT,save,sha
sys.path.insert(0,str(HERE/'verify'))
import pd_reference as pd
import pd_verify
EVL=ROOT/'experiments/2026-12-05_ev1-exploration'
HN,VN=200000.,20000.


def unpack_arrays(o,want):
    """'@' 形式の入力から、obs の want に挙げた配列だけを (shape, values) で返す。"""
    obs=o['items'][0];assert obs['@']=='dict'
    out={}
    for k,v in obs['items']:
        if k in want:out[k]=arr(v)
        if k=='observation_mask':
            for k2,v2 in v['items']:
                if 'mask_'+k2 in want:out['mask_'+k2]=arr(v2)
    return out


def arr(v):
    assert v['@']=='array' and v['dtype'] in ('<f4','float32'),v.get('dtype')
    raw=base64.b64decode(v['data']);n=len(raw)//4
    return v['shape'],struct.unpack('<%df'%n,raw)


def nn_entries(call):
    a=unpack_arrays(call['input'],{'friend_missile','mask_friend_missile'})
    (n,dim),vals=a['friend_missile'];_,mask=a['mask_friend_missile']
    out=[]
    for i in range(n):
        if mask[i]<.5:continue
        v=vals[i*dim:(i+1)*dim]
        out.append(dict(ft=float(v[7])*60.,pos=(float(v[0])*HN,float(v[1])*HN,float(v[2])*VN),tpos=(float(v[12])*HN,float(v[13])*HN,float(v[14])*VN)))
    return out,len(out)==n


def rows_of(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def calls_of(path,actors):
    per=defaultdict(list)
    with lzma.open(path,'rt') as f:
        for line in f:
            r=json.loads(line)
            if r.get('kind')=='step' and r.get('agent') in actors:per[r['agent']].append(r)
    return per


def nearest(table,relative,original):
    errors=[abs(v-relative) for v in table];low=min(errors);tie=[i for i,d in enumerate(errors) if abs(d-low)<=1e-12]
    return original if original in tie else min(tie)


def apply_pd(match):
    """実記録（L2）の行へPDを当てはめた写しと、行ごとのNNの入力 friend_missile（照合用）。"""
    legal=rows_of(match/'s1_legal.jsonl.xz');actors={r['agent'] for r in legal}
    calls=calls_of(match/'calls.jsonl.xz',actors);k=Counter();nn=[]
    for r in legal:
        c=calls[r['agent']][k[r['agent']]];k[r['agent']]+=1
        nn.append(nn_entries(c))
        # Host検査器の読み方（pd_verify.nn_friend_missiles、Kaggle側の s1_check が使う）が、この検査の読み方と同じ値になる
        got=pd_verify.nn_friend_missiles(c['input']);es,tr=nn[-1]
        assert got==dict(entries=[(e['ft'],e['tpos']) for e in es],truncated=tr),(r['input']['t'],got,es)
    # 弾ごとに発射時刻でまとめ、撃った機体を決める（最初に見えた行の味方のうち、弾の位置に最も近い機体）
    # 同じ時刻に撃った弾（同じ発射時刻）は、最初に見えた行で弾ごとに撃った機体を決め、撃った機体が1つにそろうときだけ使う（そろわなければ写しに入れない）
    shooters={}
    seen_t=set()
    for r,(entries,_) in zip(legal,nn):
        t=r['input']['t'];team=r['team']
        if (team,t) in seen_t:continue
        seen_t.add((team,t))
        first={}
        for e in entries:
            key=(team,round(t-e['ft'],2))
            if key in shooters:continue
            friends=r['input']['friends']
            if not friends:continue
            first.setdefault(key,[]).append(min(friends,key=lambda f:math.dist(f['p'],e['pos']))['name'])
        for key,names in first.items():shooters[key]=(names[0],len(names)) if len(set(names))==1 else (None,0)
    out=[];nn_rows=[];applied=0
    for r,(entries,truncated) in zip(legal,nn):
        r=copy.deepcopy(r);inp=r['input'];d=r['decision'];own=inp['own'];t=inp['t']
        mine=[(e['ft'],e['tpos']) for e in entries if shooters.get((r['team'],round(t-e['ft'],2)),(None,0))[0]==own]
        launched=sum(n for (team,lt),(who,n) in shooters.items() if team==r['team'] and who==own and lt<=t+1e-9)
        me=[f for f in inp['friends'] if f['name']==own];assert len(me)==1
        before=r['applied_action']['turn']
        rec=dict(applied=False,nn_turn=before,applied_turn=before,flight_time=None,target_p=None,bearing=None,reason=None,
                 missiles=[[ft,list(tp)] for ft,tp in mine],launched=launched,total=launched+me[0]['ammo'])
        got=pd.decide(own,tuple(me[0]['p']),[(ft,tuple(tp)) for ft,tp in mine],d.get('strikers'),pd_verify.turn_changed(d),inp.get('own_mws'))
        rec.update(got)
        if got['applied']:
            b=got['bearing'];wanted=[math.cos(b)*x+math.sin(b)*y for x,y in zip(*r['team_basis'])]
            rel=math.atan2(sum(x*y for x,y in zip(wanted,r['body_basis'][1])),sum(x*y for x,y in zip(wanted,r['body_basis'][0])))
            sel=nearest(r['turn_table'],rel,before);rec.update(body_relative_bearing=rel,applied_turn=sel)
            r['applied_action']['turn']=sel;d['applied_turn']=sel;applied+=1
        d['pd']=rec;out.append(r);nn_rows.append(dict(entries=[(e['ft'],e['tpos']) for e in entries],truncated=truncated))
    return out,nn_rows,applied


def rejects(rows,nn):
    """改ざんの写しを作り、それぞれ pd_verify が拒否することを確かめる。"""
    res={}
    def trial(label,mutate,use_nn=True):
        rs=copy.deepcopy(rows);nr=copy.deepcopy(nn)
        if not mutate(rs,nr):res[label]='not applicable';return
        try:pd_verify.check_match(rs,'PDL',nr if use_nn else None);res[label]='accepted'
        except AssertionError as e:res[label]='rejected: '+str(e)[:120]
    def first(rs,cond):
        return next((r for r in rs if cond(r)),None)
    ap=lambda r:r['decision']['pd']['applied']
    def undo_applied(rs,nr):
        r=first(rs,lambda r:ap(r) and r['decision']['pd']['applied_turn']!=r['decision']['pd']['nn_turn'])
        if r is None:return False
        p=r['decision']['pd'];p['applied']=False;p['bearing']=None;p['reason']='no recent own launch';p.pop('body_relative_bearing')
        return True
    def outside(rs,nr):
        r=first(rs,lambda r:ap(r) and len(r['decision']['pd']['missiles'])==1)
        if r is None:return False
        r['decision']['pd']['missiles'][0][0]=15.5;return True
    def shift_target(rs,nr):
        r=first(rs,ap)
        if r is None:return False
        p=r['decision']['pd']
        for m in p['missiles']:
            if m[0]==p['flight_time']:m[1][0]+=1000.
        p['target_p'][0]+=1000.;return True
    def launched(rs,nr):
        r=first(rs,lambda r:r['decision']['pd']['launched']>0)
        if r is None:return False
        r['decision']['pd']['launched']+=1;return True
    def missing(rs,nr):
        rs[len(rs)//2]['decision'].pop('pd');return True
    def not_in_nn(rs,nr):
        i=next((i for i,r in enumerate(rs) if ap(r)),None)
        if i is None:return False
        p=rs[i]['decision']['pd']
        for m in p['missiles']:
            if m[0]==p['flight_time']:m[0]+=.01
        p['flight_time']+=.01;return True
    def mws(rs,nr):
        r=first(rs,ap)
        if r is None:return False
        r['input']['own_mws']=True;return True
    def p1(rs,nr):
        r=first(rs,lambda r:ap(r) and r['decision'].get('p1') is not None)
        if r is None:return False
        r['decision']['p1']['applied']=True;return True
    def silent_turn(rs,nr):
        r=first(rs,lambda r:not ap(r) and not r['decision']['pd']['reason'].startswith('invalid'))
        r['applied_action']['turn']=(r['applied_action']['turn']+1)%len(r['turn_table']);r['decision']['applied_turn']=r['applied_action']['turn']
        r['decision']['pd']['applied_turn']=r['applied_action']['turn'];return True
    def invalid_turn(rs,nr):
        r=first(rs,ap)
        if r is None:return False
        p=r['decision']['pd'];p['applied']=False;p['reason']='invalid: test';p.pop('body_relative_bearing');return True
    def striker(rs,nr):
        r=first(rs,ap)
        if r is None:return False
        r['decision']['strikers']=[r['input']['own']];return True
    def extra_key(rs,nr):
        rs[0]['decision']['pd']['note']='x';return True
    def base_w1(rs,nr):
        r=first(rs,lambda r:r['decision'].get('w1',{}).get('applied'))
        if r is None:return False
        r['applied_action']['target']=r['decision']['w1']['nn_target'];return True
    for label,fn in (('undo applied',undo_applied),('missile outside the window',outside),('shifted target',shift_target),('launched count',launched),
                     ('missing pd record',missing),('missile not in the NN input',not_in_nn),('under own MWS',mws),('after P1',p1),
                     ('turn changed without PD',silent_turn),('invalid but turned',invalid_turn),('striker',striker),('extra record key',extra_key),('base W1 target',base_w1)):
        trial(label,fn)
    return res


def main():
    matches=sorted(Path(p).parent for p in glob.glob(str(EVL/'runs/exploration_*_01/job01/recovered/files/*/matches/*_G_*_L2_normal/s1_legal.jsonl.xz')))
    assert len(matches)>=40,len(matches)
    matches=matches[:60]
    per_opp=defaultdict(list);n_rows=0;nn_matched=0;nn_rows=0;applied_total=0;kept=Counter();sample=None
    for m in matches:
        rows,nn,applied=apply_pd(m)
        got=pd_verify.check_match(rows,'PDL',nn)
        assert got['pd_applied']==applied and got['pd_records']==len(rows),(m.name,got,applied)
        opp=m.name.split('_')[5];per_opp[opp].append(applied)
        n_rows+=len(rows);nn_matched+=got['pd_nn_matched'];nn_rows+=got['pd_nn_rows'];applied_total+=applied
        for k in ('pd_striker','pd_no_recent','pd_other_rule','pd_own_mws','pd_above','pd_no_roles','pd_changed','pd_recent_rows'):kept[k]+=got[k]
        if sample is None and applied>=5:sample=(rows,nn)
    rej=rejects(*sample)
    bad={k:v for k,v in rej.items() if not v.startswith('rejected')}
    assert not bad,bad
    out=dict(status='passed',matches=len(matches),rows=n_rows,pd_applied_rows=applied_total,pd_rows_per_match=applied_total/len(matches),
             pd_rows_per_match_by_opponent={k:dict(matches=len(v),mean=sum(v)/len(v),min=min(v),max=max(v)) for k,v in sorted(per_opp.items())},
             nn_rows_checked=nn_rows,nn_missiles_matched=nn_matched,kept_counts=dict(kept),rejections=rej,
             note='PD applied to real L2 records (EVL exploration G block) assuming the NN turn continues; the count is the expectation for the mechanism check',
             source_matches_sha256={m.name:sha(m/'s1_legal.jsonl.xz') for m in matches},
             files_sha256={n:sha(HERE/n) for n in ('test_verify.py','verify/pd_verify.py','verify/pd_reference.py')})
    save(HERE/'verify_checks.json',out);print({k:v for k,v in out.items() if k not in ('source_matches_sha256','files_sha256','rejections')});print({k:v[:60] for k,v in rej.items()})

if __name__=='__main__':main()
