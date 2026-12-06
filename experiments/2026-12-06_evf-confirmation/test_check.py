"""EVF探索の verify_case（verify.py）を、Kaggleの実記録で確かめる（Hostのみ、新しい対戦0）。stdlibのみ。出力 check_test.json（local_checks.json が参照する）。
組（pair.json：土台 EVL・候補 EVF か、土台 L2・候補 LF）ごとに次を確かめる。
(1) 土台：EVL探索（experiments/2026-12-05_ev1-exploration、受理済みjob）の実記録から、土台の腕 × 5相手（HS3・HK2・BMR・B26・A25）を1試合ずつ。
    EVL探索の外部traceは EVF の旗と control の記録を持たないので、写しの s1_probe_manifest.json に EVASION_FAST=None・EVF_control_hook=False と、
    control の記録（空の evf_control.jsonl.xz、行数0・SHA・呼び出し0）を足し、s1_check.json を Host の再計算で書き直す。
    相手のbytes・相手の設定・NNの数・NN行動の再生・規則の全行再計算（deploy の行）が通り、control の行が0。
(2) 候補：(1) の写しへ、EVF が出すはずの control の行を、この検査の中で独立に書いた式で作る（evf-source/test_verify.py の合成と同じ式：
    deploy と同じ時刻・更新〈次の deploy の警報の方向〉・早まった行〈次の deploy に警報が出た機体〉、EVF は早まった最初の行に独立の EV1。
    7行に1行は戦域逸脱の補正の代わりに post_dir を3°回す）。カードを候補、EVASION_FAST=True、Agent 本体のSHAを候補の値、EVF_control_hook=True、
    control の記録の証明（行数・SHA・呼び出し数＝RNGの確認数）を書き、s1_check.json を Host の再計算で書き直す。verify_case が通り、早まった行が0より多い。
    deploy の行は実記録のまま（EVF は deploy を変えない）なので、deploy と同じ時刻の行の検査は、Kaggle の実際の deploy の dstDir を EVF の式が再現することの検査になる
    （EVL の記録では EV1 で turn を変えた行も含む）。
    H：EVL 対 EVF は EVL探索の H（EVL 対 L2）の記録を、L2 対 LF は EVL探索の G の L2 対 B26 の記録を、候補 対 土台 として写したもの（相手の binding は土台の凍結member）。
(3) 拒否：腕の取り違え（土台の記録を候補・候補の記録を土台として）、control の行の欠け・土台の記録の control の行、control の記録の証明の食い違い、
    RNGの確認数の食い違い、control の行の改変（deploy の時刻に当てる、向きの 1e-9 のずれ、kind の付け替え、EV1 の記録の欠け・付け足し）、
    hook の旗の食い違い、Kaggle側の s1_check の最大のずれの値の食い違い、相手のbytes・相手の取り違え・BMRの設定の食い違い。"""
import copy,hashlib,json,lzma,math,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import verify
from common import read,save,sha
sys.path.insert(0,str(HERE/'helpers'))
import evf_verify as V
from s1_check import verify as s1_check
SCRATCH=Path('/private/tmp/claude-501/s/948434886420/scratchpad/evfe_check_test')
EVL_RUN=ROOT/'experiments/2026-12-05_ev1-exploration'
OPPONENTS=('HS3','HK2','BMR','B26','A25')
NOSE_ARMS=('EVL','EVF')
TOWARD={'EVF':True,'LF':False}


def rows(path):
    with lzma.open(path,'rt',encoding='utf-8') as s:
        for line in s:yield json.loads(line)


def matches():
    for f in sorted((EVL_RUN/'accepted').glob('*.json')):
        root=Path(read(f)['output_root'])/'matches'
        for m in sorted(root.iterdir()):yield m


def find(pred):
    for m in matches():
        if pred(read(m/'card.json')):return m
    raise AssertionError('no EVL exploration record')


def copy_case(src,name):
    d=SCRATCH/name
    if d.exists():shutil.rmtree(d)
    shutil.copytree(src,d)
    return d


def set_card(d,**kw):
    """写しのカードを書き換える。check.json に埋め込まれたカードも合わせる（拒否の検査が、カードの写し忘れでなく中身の検査で落ちるように）"""
    c=read(d/'card.json');c.update(kw);(d/'card.json').write_text(json.dumps(c))
    k=read(d/'check.json');k['card']=c;(d/'check.json').write_text(json.dumps(k))
    return c


def rejected(d,fixed):
    """拒否されたら理由の文字列（空にならない）、通ってしまったら False"""
    try:verify.verify_case(d,read(d/'card.json'),fixed);return False
    except (AssertionError,KeyError,ValueError,TypeError) as e:return ('%s: %s'%(type(e).__name__,e))[:300] or type(e).__name__


def set_module(d,variant,fixed,hook=None):
    """外部traceの腕の定数・Agent 本体のSHA・hook の有無を、腕 variant のものにする（EVL探索の記録には EVASION_FAST と hook の項目が無い）"""
    m=read(d/'s1_probe_manifest.json');v,=m['modules'].values()
    v['arm_flags']['EVASION_TOWARD_NOSE']=True if variant in NOSE_ARMS else None
    v['arm_flags']['EVASION_FAST']=True if variant in TOWARD else None
    v['EVF_control_hook']=(variant in TOWARD) if hook is None else hook
    v['Agent_source_SHA256']=fixed['EVF']['arms'][variant]['members_sha256']['R8ContestPyAgentSample01.py']
    (d/'s1_probe_manifest.json').write_text(json.dumps(m))


def write_control(d,control_rows,calls,rng_checks=None,proof_rows=None):
    """control の記録（evf_control.jsonl.xz）と、外部traceの証明（行数・SHA・呼び出し数・RNGの確認数）を書く（Kaggle側の Stream と同じ形の行）"""
    data=b''.join(json.dumps(r,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()+b'\n' for r in control_rows)
    with lzma.open(d/'evf_control.jsonl.xz','wb') as f:f.write(data)
    m=read(d/'s1_probe_manifest.json')
    m.update(control_rows=len(control_rows),control_calls=calls,control_RNG_checks=calls if rng_checks is None else rng_checks,
             control_stream=dict(rows=len(control_rows) if proof_rows is None else proof_rows,uncompressed_bytes=len(data),uncompressed_sha256=hashlib.sha256(data).hexdigest(),
                                 compressed_bytes=(d/'evf_control.jsonl.xz').stat().st_size,encoding='full-packed-JSON-lzma-v1'))
    (d/'s1_probe_manifest.json').write_text(json.dumps(m))


def rewrite_check(d):
    """Kaggle側の s1_check.json を Host の再計算で書き直す（再計算が通らない改変の写しは書き直さない＝元の値のまま）"""
    try:p=s1_check(d)
    except (AssertionError,KeyError,ValueError,TypeError):return None
    (d/'s1_check.json').write_text(json.dumps(p));return p


# ---- control の行の独立な合成（evf-source/test_verify.py と同じ式。検査器 evf_verify とは別に書いたもの） ----
def indep_dir(dirs,offset_rad,pitch_rad):
    sx=sum(d[0] for d in dirs);sy=sum(d[1] for d in dirs)
    if math.hypot(sx,sy)<=1e-12:return None
    az=math.atan2(-sy,-sx)+offset_rad
    return [math.cos(az)*math.cos(pitch_rad),math.sin(az)*math.cos(pitch_rad),-math.sin(pitch_rad)]


def indep_ev1(dirs,yaw,turn,table):
    """独立の EV1：方向の和の逆向きの方位から機首の方位を引き [−180,180) へ。大きさ135°以上なら −sign×45° の番号。"""
    sx=sum(d[0] for d in dirs);sy=sum(d[1] for d in dirs)
    if math.hypot(sx,sy)<=1e-12:return turn,False,None
    away=math.degrees(math.atan2(-sy,-sx)-yaw);away=(away+180.)%360.-180.
    if abs(away)<135.:return turn,False,math.radians(away)
    want=-45. if away>=0 else 45.
    hits=[i for i,v in enumerate(table) if abs(math.degrees(v)-want)<1e-7]
    return (hits[0],True,math.radians(away)) if len(hits)==1 else (turn,False,math.radians(away))


def synth(deploys,ev1_on):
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
                c,s=math.cos(math.radians(3.)),math.sin(math.radians(3.));post=[c*dst[0]-s*dst[1],s*dst[0]+c*dst[1],dst[2]]
            row=dict(kind='evf_control',agent=d['agent'],team=d['team'],record=dict(parent=name,t=t,kind=kind,applied=applied,reason=reason,tracks=len(dirs),
                     directions=[list(x) for x in dirs],body_yaw=float(yaw),memory=dict(memory),turn=turn,pitch=pitch,ev1=ev1,dst_dir=None if dst is None else list(dst),
                     before_dir=before,away_azimuth=None),post_dir=post)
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
                    ev1=dict(applied=applied,applied_turn=turn,away=away,reason='degenerate MWS direction' if away is None else
                             ('front missile: evade toward the nose' if applied else 'missile not from the front'))
                dst=indep_dir(dirs,table[turn],pt[nn['pitch']])
                if dst is None:
                    emit(d,td+start,'early_first',dirs,yaw,mem,turn,nn['pitch'],False,V.REASON_DEGENERATE,None,ev1);continue
                emit(d,td+start,'early_first',dirs,yaw,mem,turn,nn['pitch'],True,V.REASON_APPLIED,dst,ev1)
                if start==1.:
                    emit(d,td+2.,'early_cont',dirs,yaw,dict(mem,turn=turn,early_t=td+1.),turn,nn['pitch'],True,V.REASON_APPLIED,dst)
    return out


def calls_of(control_rows):
    return max(1,len({(r['agent'],r['record']['t']) for r in control_rows}))


def make_base(src,name,fixed):
    d=copy_case(src,name);set_module(d,verify.BASE,fixed);write_control(d,[],0);rewrite_check(d)
    return d


def make_cand(base_dir,name,fixed,**card):
    d=copy_case(base_dir,name)
    deploys=[r for r in rows(d/'s1_legal.jsonl.xz') if r.get('kind')=='deploy']
    cr=synth(deploys,TOWARD[verify.CAND])
    set_module(d,verify.CAND,fixed);set_card(d,variant=verify.CAND,**card);write_control(d,cr,calls_of(cr));rewrite_check(d)
    return d,cr


def tampered(cand_dir,name,mutate,fixed,keep_check=True):
    """候補の写しの control の行を mutate で改変し、証明（行数・SHA）は書き直す（中身の検査で落ちることを確かめるため）。s1_check.json は元の値のまま。"""
    d=copy_case(cand_dir,name);cr=list(rows(d/'evf_control.jsonl.xz'));cr=mutate(cr) or cr
    write_control(d,cr,calls_of(cr))
    if not keep_check:rewrite_check(d)
    return rejected(d,fixed)


def main():
    fixed=read(HERE/'source_manifest.json');BASE,CAND=verify.BASE,verify.CAND
    assert (BASE,CAND) in (('EVL','EVF'),('L2','LF')) and fixed['EVF']['pair']==dict(base=BASE,cand=CAND)
    if SCRATCH.exists():shutil.rmtree(SCRATCH)
    SCRATCH.mkdir(parents=True)
    out=dict(pair=dict(base=BASE,cand=CAND),base=[],cand=[],rejections={},source_run='experiments/2026-12-05_ev1-exploration (accepted jobs)')
    bases={};cands={}
    # (1) 土台・(2) 候補：5相手
    for o in OPPONENTS:
        m=find(lambda c,o=o:c['block']=='G' and c['opponent']==o and c['variant']==BASE)
        b=make_base(m,'base_'+o,fixed);c,p,size,sec=verify.verify_case(b,read(b/'card.json'),fixed)
        assert p['rules']['evf_rows']==0 and not any(k.startswith('evf_max') for k in p)
        out['base'].append(dict(case=m.name,opponent=o,records=p['records'],bytes=size,ev1_applied=p['rules'].get('ev1_applied')))
        bases[o]=b
        cd,cr=make_cand(b,'cand_'+o,fixed,card_id=read(b/'card.json')['card_id'].replace('_'+BASE+'_normal','_'+CAND+'_normal'))
        c,p,size,sec=verify.verify_case(cd,read(cd/'card.json'),fixed);r=p['rules']
        assert r['evf_rows']==len(cr)>0 and r['evf_deploy_tick']>0 and p['evf_max_deploy_dev']<=1e-9
        if CAND=='LF':assert r['evf_ev1_changed_early']==0
        out['cand'].append(dict(case=m.name,opponent=o,control_rows=r['evf_rows'],deploy_tick=r['evf_deploy_tick'],update=r['evf_update'],early_first=r['evf_early_first'],
                                early_applied=r['evf_early_applied'],ev1_changed_early=r['evf_ev1_changed_early'],corrected=r['evf_corrected'],
                                max_deploy_dev=p['evf_max_deploy_dev'],max_dev=p['evf_max_dev']))
        cands[o]=cd
    assert sum(x['early_applied'] for x in out['cand'])>0,out['cand']
    if CAND=='EVF':assert sum(x['ev1_changed_early'] for x in out['cand'])>0,out['cand']
    # H：候補 対 土台
    if BASE=='EVL':
        m=find(lambda c:c['block']=='H' and c['variant']=='EVL' and c['opponent']=='L2');label='EVL exploration H (EVL vs L2) relabelled as EVF vs EVL'
    else:
        m=find(lambda c:c['block']=='G' and c['variant']=='L2' and c['opponent']=='B26');label='EVL exploration G (L2 vs B26) relabelled as H, LF vs L2'
    h=copy_case(m,'H_src');set_module(h,BASE,fixed);write_control(h,[],0)
    card=read(h/'card.json');hid=card['card_id']
    hid=f"{card['phase']}_J{card['job']:02d}_U{card['unit']:02d}_H_S_{BASE}_{card['color']}_{CAND}_normal"
    (h/'opponent_binding.json').write_text(json.dumps(dict(opponent=BASE,members_sha256=fixed['EVF']['arms'][BASE]['members_sha256'])))
    set_card(h,block='H',opponent=BASE,card_id=hid)
    hd,cr=make_cand(h,'cand_H',fixed)
    c,p,size,sec=verify.verify_case(hd,read(hd/'card.json'),fixed)
    assert p['rules']['evf_rows']==len(cr) and read(hd/'card.json')['block']=='H'
    out['cand'].append(dict(case=m.name,opponent=label,control_rows=p['rules']['evf_rows'],early_applied=p['rules']['evf_early_applied'],max_deploy_dev=p['evf_max_deploy_dev']))
    # (3) 拒否
    R=out['rejections'];nn_base=bases['B26'];bmr_base=bases['BMR'];bmr_cand=cands['BMR'];nn_cand=cands['HK2']
    d=copy_case(bmr_base,'x_base_as_cand');set_card(d,variant=CAND);R['base record labelled candidate']=rejected(d,fixed)
    d=copy_case(bmr_cand,'x_cand_as_base');set_card(d,variant=BASE);R['candidate record labelled base']=rejected(d,fixed)
    d=copy_case(nn_cand,'x_cand_no_rows');write_control(d,[],5);R['candidate without control rows']=rejected(d,fixed)
    d=copy_case(nn_base,'x_base_with_rows');write_control(d,list(rows(nn_cand/'evf_control.jsonl.xz')),7);R['control rows in a base record']=rejected(d,fixed)
    d=copy_case(nn_cand,'x_stream_changed');cr=list(rows(d/'evf_control.jsonl.xz'))
    data=b''.join(json.dumps(r,separators=(',',':'),ensure_ascii=False).encode()+b'\n' for r in cr+cr[:1])
    with lzma.open(d/'evf_control.jsonl.xz','wb') as f:f.write(data)
    R['control stream changed after the manifest']=rejected(d,fixed)
    d=copy_case(nn_cand,'x_rng');m_=read(d/'s1_probe_manifest.json');m_['control_RNG_checks']-=1;(d/'s1_probe_manifest.json').write_text(json.dumps(m_))
    R['RNG checks differ from control calls']=rejected(d,fixed)
    d=copy_case(nn_cand,'x_hook_flag');set_module(d,CAND,fixed,hook=False);R['hook flag false in a candidate']=rejected(d,fixed)
    def at_deploy(cr):
        r=next(r for r in cr if r['record']['kind']=='deploy_tick');r['record'].update(applied=True,reason=V.REASON_APPLIED)
    R['applied at a deploy tick']=tampered(nn_cand,'x_deploy_tick',at_deploy,fixed)
    def shifted(cr):
        r=next(r for r in cr if r['record']['applied']);r['record']['dst_dir'][0]+=1e-9
    R['direction off by 1e-9']=tampered(nn_cand,'x_shift',shifted,fixed)
    def relabel(cr):
        r=next(r for r in cr if r['record']['kind']=='update');r['record']['kind']='early_first'
    R['kind relabelled (update as early_first)']=tampered(nn_cand,'x_kind',relabel,fixed)
    def first_early(cr):return next(r for r in cr if r['record']['kind']=='early_first')
    if CAND=='EVF':
        def drop_ev1(cr):first_early(cr)['record']['ev1']=None
        R['EV1 record dropped on the first early row']=tampered(nn_cand,'x_ev1_drop',drop_ev1,fixed)
    else:
        def add_ev1(cr):first_early(cr)['record']['ev1']=dict(applied=False,applied_turn=first_early(cr)['record']['turn'],away=0.0,reason='missile not from the front')
        R['EV1 record added to an LF row']=tampered(nn_cand,'x_ev1_add',add_ev1,fixed)
    d=copy_case(nn_cand,'x_kaggle_report');k=read(d/'s1_check.json');k['evf_max_dev']+=1e-13;(d/'s1_check.json').write_text(json.dumps(k))
    R['Kaggle-side evf_max_dev beyond the tolerance']=rejected(d,fixed)
    d=copy_case(nn_base,'x_opp_bytes');good=read(d/'opponent_binding.json')
    (d/'opponent_binding.json').write_text(json.dumps(dict(good,members_sha256=dict(good['members_sha256'],**{'model.pth':'0'*64}))))
    R['opponent bytes mismatch']=rejected(d,fixed)
    d=copy_case(bmr_cand,'x_bmr_as_hs3');set_card(d,opponent='HS3');R['BMR record labelled HS3']=rejected(d,fixed)
    d=copy_case(nn_base,'x_nn_as_bmr');(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='BMR',members_sha256=read(HERE/'evf_opponents.json')['members_sha256']['BMR'])))
    set_card(d,opponent='BMR');R['NN opponent record labelled BMR']=rejected(d,fixed)
    assert all(R.values()),{k:v for k,v in R.items() if not v}
    # 元の写しは通る（拒否が別の写しの改変で起きていないこと）
    for d in (nn_base,bmr_base,bmr_cand,nn_cand,hd):assert verify.verify_case(d,read(d/'card.json'),fixed)
    out['status']='passed'
    out['note']=('EVL探索の実記録は外部traceが EVF の旗・control の記録を持たないため、写しにだけ足した（土台は行0、候補はこの検査の中で独立に合成した control の行）。'
                 'deploy の行は実記録のまま。Kaggle上の control の hook の実動作（native）は先頭jobで確かめる。H は相手を土台として写したもの。')
    save(HERE/'check_test.json',out)
    print(json.dumps(dict(status='passed',pair=out['pair'],base=len(out['base']),cand=len(out['cand']),rejections=len(R),
        early_applied=[x.get('early_applied') for x in out['cand']],max_deploy_dev=max(x['max_deploy_dev'] for x in out['cand']))))

if __name__=='__main__':main()
