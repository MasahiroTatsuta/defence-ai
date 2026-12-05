"""Host検査器 verify/evf_verify.py の検査。出力 verify_checks.json。
(1) 実記録への当てはめ：V3 の L2×BMR の実記録（32試合）の deploy の行から、EVF が出すはずの control の記録を、この検査の中で独立に書いた式
    （方向の和の逆向き〈正規化しない atan2〉＋ずらし、ピッチ。早まった最初の行は独立に書いた EV1）で作り、検査器が合格させる。
    deploy と同じ時刻の行は、Kaggle の実際の deploy が出した dstDir と 1e-9 以内で一致しなければならないので、実記録の deploy の回避の式の再現も確かめる。
    - LF（EV1なし）：実記録の deploy の行をそのまま使う。
    - EVF（EV1あり）：自機MWSの deploy の行の turn を独立の EV1 で置き換え、dstDir を独立の式で作り直した写し（合成）を使う。
    control の行の方向は、次の deploy の行の方向（自機MWSが続く・始まる区間）を使う（誘導弾の方向が変わる場面の代わり、合成）。
(2) 違反の拒否：向き・kind・deploy の時刻に当てる・memory・保つ turn・EV1 の記録・記録の欠け・invalid・before_dir・時刻のずれ・
    deploy の時刻の方向・EV1 の無い腕の EV1 の記録・退化の偽り・deploy の記録の dstDir との食い違い・最初の行の EV1 を外す・重複・Agent の取り違えを拒否する。"""
import copy,glob,json,lzma,math,sys
from pathlib import Path
from common import HERE,ROOT,save,sha
sys.path.insert(0,str(HERE/'verify'))
import evf_verify as V
V3=ROOT/'experiments/2026-12-05_v3-screen'
TURN_DEG=None


def rows(path):
    with lzma.open(path,'rt',encoding='utf-8') as s:
        for line in s:yield json.loads(line)


def indep_dir(dirs,offset_rad,pitch_rad):
    sx=sum(d[0] for d in dirs);sy=sum(d[1] for d in dirs)
    if math.hypot(sx,sy)<=1e-12:return None
    az=math.atan2(-sy,-sx)+offset_rad
    return [math.cos(az)*math.cos(pitch_rad),math.sin(az)*math.cos(pitch_rad),-math.sin(pitch_rad)]


def indep_ev1(dirs,yaw,turn,table):
    """独立の EV1：方向の和の逆向きの方位から機首の方位を引き [−180,180) へ。大きさ135°以上なら −sign×45° の番号（0は＋側＝−45°）。"""
    sx=sum(d[0] for d in dirs);sy=sum(d[1] for d in dirs)
    if math.hypot(sx,sy)<=1e-12:return turn,False,None
    away=math.degrees(math.atan2(-sy,-sx)-yaw);away=(away+180.)%360.-180.
    if abs(away)<135.:return turn,False,math.radians(away)
    want=-45. if away>=0 else 45.
    hits=[i for i,v in enumerate(table) if abs(math.degrees(v)-want)<1e-7]
    return (hits[0],True,math.radians(away)) if len(hits)==1 else (turn,False,math.radians(away))


def deploys_of(path,ev1_on):
    out=[]
    for r in rows(path):
        if r.get('kind')!='deploy':continue
        r=copy.deepcopy(r)
        if ev1_on and r['mws_directions']:
            # 合成：EVL の deploy なら、自機MWSの行の turn は EV1 の後。dstDir も独立の式で作り直す
            turn,applied,_=indep_ev1(r['mws_directions'],r['body_yaw'],r['nn_action']['turn'],r['evasion_turn_table'])
            r['applied_action']=dict(r['applied_action'],turn=turn)
            r['dstDir']=indep_dir(r['mws_directions'],r['evasion_turn_table'][turn],r['pitch_table'][r['applied_action']['pitch']])
        out.append(r)
    return out


def synth(deploys,ev1_on):
    """deploy の行から、EVF が出すはずの control の行を独立に作る。"""
    by={}
    for d in deploys:by.setdefault(d['fighter'],[]).append(d)
    out=[];k=0
    for name,ds in by.items():
        ds.sort(key=lambda d:d['input']['t'])
        last=None
        def emit(d,t,kind,dirs,yaw,memory,turn,pitch,applied,reason,dst,ev1=None):
            nonlocal last,k
            before=None
            if applied:
                before=list(last['post_dir']) if last is not None and abs(last['record']['t']-(t-1.))<1e-9 else [1.,0.,0.]
            post=list(dst) if dst is not None and kind!='deploy_tick' else list(d['dstDir'])
            if applied and k%7==3:
                c,s=math.cos(math.radians(3.)),math.sin(math.radians(3.));post=[c*dst[0]-s*dst[1],s*dst[0]+c*dst[1],dst[2]]   # 戦域逸脱の補正が効いた行の代わり
            row=dict(kind='evf_control',agent=d['agent'],team=d['team'],record=dict(parent=name,t=t,kind=kind,applied=applied,reason=reason,tracks=len(dirs),
                     directions=[list(x) for x in dirs],body_yaw=float(yaw),memory=dict(memory),turn=turn,pitch=pitch,ev1=ev1,dst_dir=None if dst is None else list(dst),
                     before_dir=before,away_azimuth=None),post_dir=post,command_dir=list(post))
            out.append(row);last=row;k+=1
        for i,d in enumerate(ds):
            td=d['input']['t'];nxt=ds[i+1] if i+1<len(ds) and abs(ds[i+1]['input']['t']-td-3.)<1e-9 else None
            nn=d['nn_action'];ap=d['applied_action'];table=d['evasion_turn_table'];pt=d['pitch_table']
            if d['mws_directions']:
                mem=dict(t=td,mws=True,nn_turn=nn['turn'],nn_pitch=nn['pitch'],turn=ap['turn'],pitch=ap['pitch'],early_t=None)
                dst=indep_dir(d['mws_directions'],table[ap['turn']],pt[ap['pitch']])
                emit(d,td,'deploy_tick',d['mws_directions'],d['body_yaw'],mem,ap['turn'],ap['pitch'],False,V.REASON_DEPLOY,dst)
                dirs=nxt['mws_directions'] if nxt is not None and nxt['mws_directions'] else d['mws_directions']
                yaw=nxt['body_yaw'] if nxt is not None else d['body_yaw']
                for dt in (1.,2.):
                    dst=indep_dir(dirs,table[ap['turn']],pt[ap['pitch']])
                    if dst is None:emit(d,td+dt,'update',dirs,yaw,mem,ap['turn'],ap['pitch'],False,V.REASON_DEGENERATE,None)
                    else:emit(d,td+dt,'update',dirs,yaw,mem,ap['turn'],ap['pitch'],True,V.REASON_APPLIED,dst)
            elif nxt is not None and nxt['mws_directions']:
                dirs=nxt['mws_directions'];yaw=nxt['body_yaw'];start=1. if i%2 else 2.
                mem=dict(t=td,mws=False,nn_turn=nn['turn'],nn_pitch=nn['pitch'],turn=None,pitch=nn['pitch'],early_t=None)
                turn=nn['turn'];ev1=None
                if ev1_on:
                    turn,applied,away=indep_ev1(dirs,yaw,nn['turn'],table)
                    ev1=dict(applied=applied,applied_turn=turn,away=away,reason=None)
                dst=indep_dir(dirs,table[turn],pt[nn['pitch']])
                if ev1_on:
                    # reason は ev1_reference の文言（独立の判定の結果の写し。文言そのものの正しさは ev1 の検査が確かめ済み）
                    ev1['reason']='degenerate MWS direction' if away is None else ('front missile: evade toward the nose' if ev1['applied'] else 'missile not from the front')
                if dst is None:
                    emit(d,td+start,'early_first',dirs,yaw,mem,turn,nn['pitch'],False,V.REASON_DEGENERATE,None,ev1)
                    continue
                emit(d,td+start,'early_first',dirs,yaw,mem,turn,nn['pitch'],True,V.REASON_APPLIED,dst,ev1)
                if start==1.:
                    mem2=dict(mem,turn=turn,early_t=td+1.)
                    emit(d,td+2.,'early_cont',dirs,yaw,mem2,turn,nn['pitch'],True,V.REASON_APPLIED,dst)
    return out


def rejects(fn,deploys,controls,ev1_on):
    D=copy.deepcopy(deploys);C=copy.deepcopy(controls)
    fn(D,C)
    try:V.check_match(D,C,ev1_on);return False
    except (AssertionError,KeyError,TypeError,ValueError):return True


def first(C,pred):
    return next(r for r in C if pred(r['record']))


def main():
    files=sorted(glob.glob(str(V3/'runs/*/job01/recovered/files/*/matches/*_L2_*/s1_legal.jsonl.xz')))
    assert len(files)==32,len(files)
    totals={}
    sample=None
    for ev1_on in (False,True):
        t=dict(matches=0,rows=0,deploy_tick=0,update=0,early_first=0,early_cont=0,degenerate=0,applied=0,early_applied=0,ev1_changed_early=0,reached=0,corrected=0,
               consecutive_checked=0,max_dev=0.,max_deploy_dev=0.)
        for f in files:
            D=deploys_of(f,ev1_on);C=synth(D,ev1_on)
            c=V.check_match(D,C,ev1_on)
            assert c['rows']==len(C)
            for k in t:
                if k=='matches':continue
                t[k]=max(t[k],c[k]) if k.startswith('max') else t[k]+c[k]
            t['matches']+=1
            if sample is None and c['early_first']>0 and c['early_cont']>0 and c['update']>0:sample=f
        assert t['deploy_tick']>0 and t['update']>0 and t['early_first']>0 and t['early_cont']>0 and t['consecutive_checked']>0 and t['reached']>0 and t['corrected']>0,t
        if ev1_on:assert t['ev1_changed_early']>0,t
        else:assert t['ev1_changed_early']==0,t
        assert t['max_deploy_dev']<=1e-9,t
        totals['EVF' if ev1_on else 'LF']=t
    # 実記録の deploy の回避の式の再現（LF の deploy_tick の行は、実際の deploy の dstDir と照合済み）
    assert totals['LF']['deploy_tick']>1000 and totals['LF']['max_deploy_dev']<1e-12,totals['LF']
    # 違反の拒否（EVF の写しで、早まった行・更新の行・deploy の時刻の行がそろう試合）
    rejected={}
    for ev1_on in (True,False):
        D=deploys_of(sample,ev1_on);C=synth(D,ev1_on)
        V.check_match(D,C,ev1_on)
        upd=lambda r:r['kind']=='update' and r['applied']
        cases={
         'direction off by 1e-9':lambda D,C:first(C,upd)['record'].update(dst_dir=[x+1e-9 for x in first(C,upd)['record']['dst_dir']]),
         'update relabelled early_cont':lambda D,C:first(C,upd)['record'].update(kind='early_cont'),
         'applied at a deploy tick':lambda D,C:first(C,lambda r:r['kind']=='deploy_tick')['record'].update(applied=True),
         'memory NN turn':lambda D,C:first(C,upd)['record']['memory'].update(nn_turn=(first(C,upd)['record']['memory']['nn_turn']+1)%11),
         'memory MWS flag':lambda D,C:first(C,upd)['record']['memory'].update(mws=False),
         'early_cont with another turn':lambda D,C:first(C,lambda r:r['kind']=='early_cont')['record'].update(turn=(first(C,lambda r:r['kind']=='early_cont')['record']['turn']+1)%11),
         'missing deploy-tick row':lambda D,C:C.remove(first(C,lambda r:r['kind']=='deploy_tick')),
         'invalid row':lambda D,C:first(C,upd)['record'].update(kind='invalid'),
         'before_dir not the previous post_dir':lambda D,C:next(r for r in C if r['record']['kind']=='update' and r['record']['applied'] and r['record']['t']%3==2.)['record'].update(before_dir=[0.,1.,0.]),
         'control row 3 s after its deploy':lambda D,C:D.remove(next(d for d in D if d['fighter']==first(C,upd)['record']['parent'] and abs(d['input']['t']-first(C,upd)['record']['memory']['t'])<1e-9)),
         'deploy-tick directions differ':lambda D,C:first(C,lambda r:r['kind']=='deploy_tick')['record']['directions'][0].__setitem__(0,first(C,lambda r:r['kind']=='deploy_tick')['record']['directions'][0][0]+1e-9),
         'degenerate claimed':lambda D,C:first(C,upd)['record'].update(applied=False,reason=V.REASON_DEGENERATE,dst_dir=None),
         'deploy dstDir differs (native formula)':lambda D,C:next(d for d in D if d['mws_directions'])['dstDir'].__setitem__(0,next(d for d in D if d['mws_directions'])['dstDir'][0]+1e-6),
         'duplicate row':lambda D,C:C.append(copy.deepcopy(first(C,upd))),
         'agent mismatch':lambda D,C:next(r for r in C if r['record']['kind']=='update').update(agent='other'),
         'turn of the update row':lambda D,C:first(C,upd)['record'].update(turn=(first(C,upd)['record']['turn']+1)%11),
        }
        if ev1_on:
            cases['EV1 record flipped']=lambda D,C:first(C,lambda r:r['kind']=='early_first' and r['ev1'] is not None)['record']['ev1'].update(applied=not first(C,lambda r:r['kind']=='early_first')['record']['ev1']['applied'])
            cases['first early row without EV1']=lambda D,C:[first(C,lambda r:r['kind']=='early_first' and r['ev1']['applied'])['record'].update(
                turn=first(C,lambda r:r['kind']=='early_first' and r['ev1']['applied'])['record']['memory']['nn_turn'])]
        else:
            cases['EV1 record without EV1']=lambda D,C:first(C,lambda r:r['kind']=='early_first')['record'].update(ev1=dict(applied=False,applied_turn=0,away=0.,reason='x'))
        for label,fn in cases.items():
            ok=rejects(fn,D,C,ev1_on)
            rejected[('EVF' if ev1_on else 'LF')+': '+label]=ok
    assert all(rejected.values()),[k for k,v in rejected.items() if not v]
    out=dict(status='passed',real_records=dict(source='experiments/2026-12-05_v3-screen L2 x BMR',matches=len(files),files_sha256={Path(f).relative_to(ROOT).as_posix():sha(f) for f in files}),
             totals=totals,rejected=sorted(rejected),sample_match=Path(sample).relative_to(ROOT).as_posix(),
             note='LF: real deploy records as recorded (deploy-tick rows checked against the native dstDir). EVF: deploy records with EV1 applied by an independent rule (synthetic copy). Control rows are synthetic, built by an independent formula.',
             files_sha256={n:sha(HERE/n) for n in ('test_verify.py','verify/evf_verify.py','verify/evf_reference.py','verify/ev1_reference.py')})
    save(HERE/'verify_checks.json',out);print(json.dumps(dict(totals=totals,rejected=len(rejected)),ensure_ascii=False))


if __name__=='__main__':main()
