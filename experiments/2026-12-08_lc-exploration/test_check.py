"""LC探索の verify_case（verify.py）を、Kaggleの実記録で確かめる（Hostのみ、新しい対戦0）。stdlibのみ。出力 check_test.json（local_checks.json が参照する）。
実記録は EVF探索（experiments/2026-12-05_evf-exploration、土台 L2・候補 LF、相手は LC と同じ HS3・HK2・BMR・B26・A25・H の L2）の先頭2job。
(1) L2：EVF探索の L2 の G の実記録（相手 BMR・B26・A25・HS3・HK2）。外部trace（s1_probe）の arm_flags に RC探索以降の名前（ESCORT_RANGE_M・POST_LAUNCH_DRAG・SHOT_RANGE_CAP、値 None）を足す。
    相手のbytes・相手の設定・NNの数・NN行動の再生・規則の全行再計算（l2_verify、control の行が0）が通り、e2・pd・rc の集計が無い。
(2) LC：EVF探索の LF の実記録（G：BMR・B26・A25・HS3、H：相手 L2）へ、lc-source の test_verify.compose で E2 → PD → RC を当てはめた写し。
    LF と LC は Agent本体（R8ContestPyAgentSample01.py）が同じbytesで、EVF の control の行（evf_control.jsonl.xz）は実記録のまま使う。
    PD が turn を変えた行は、deploy の出力（last_action_obs[0] と dstDir の水平の向き）も適用した turn の値へ書き直す（PD2探索の test_check と同じ式）。
    カードを LC、arm_flags を LC の値（E2・EVF・PD・RC の旗）にし、stream の証明と s1_check.json を Host の再計算で書き直す。verify_case が通り、4因子の当たった行が0より多い。
(3) 拒否：相手のbytesの食い違い、相手の取り違え（BMRの記録を HS3 として）、腕の取り違え（L2の記録を LC、LCの記録を L2 として）、
    BMRの設定の食い違い（NNの相手の記録を BMR として）、規則の記録の改変（E2・PD・RC を戻す・記録を消す、EVF の control の行で deploy の時刻に当てた扱いにする・向きを1e-9ずらす・種類を付け替える〈EVF探索の test_check と同じ〉）。
    規則の改変はどれも Hostの規則検査（s1_check）自身が拒み、Kaggle側の s1_check.json を改ざん前のものにした写しも verify_case が拒むことを確かめる。
相手のmemberの照合（opponent_pins）は全相手で、腕によらず同じであることを確かめる。"""
import hashlib,importlib.util,json,lzma,math,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import verify
from common import read,save
sys.path.insert(0,str(HERE/'helpers'))
from s1_check import verify as s1_check
import evf_verify
_spec=importlib.util.spec_from_file_location('lc_source_test_verify',ROOT/'experiments/2026-12-06_lc-source/test_verify.py')
TV=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(TV)   # compose（E2 → PD → RC の当てはめ）だけを使う。検査器は helpers と同じbytes（test_projection が照合）
EVF=ROOT/'experiments/2026-12-05_evf-exploration'
SCRATCH=Path('/private/tmp/claude-501/s/948434886420/scratchpad/lce_check_test')
NEW_FLAGS=('ESCORT_RANGE_M','POST_LAUNCH_DRAG','SHOT_RANGE_CAP')


def evf_cases(pred,limit,jobs=2):
    plan=read(EVF/'plan.json');out=[]
    for job in plan['jobs'][:jobs]:
        root=Path(read(EVF/'accepted'/(job['id']+'.json'))['output_root'])
        for card in job['cards']:
            if pred(card):out.append(root/'matches'/card['card_id'])
            if len(out)>=limit:return out
    raise AssertionError(len(out))


def copy_case(src,name):
    d=SCRATCH/name
    if d.exists():shutil.rmtree(d)
    shutil.copytree(src,d)
    return d


def set_flags(d,flags):
    m=read(d/'s1_probe_manifest.json')
    for v in m['modules'].values():
        for k in NEW_FLAGS:v['arm_flags'].setdefault(k,None)
        v['arm_flags'].update(flags)
    (d/'s1_probe_manifest.json').write_text(json.dumps(m))


def set_card(d,**kw):
    """写しのカードを書き換える。check.json に埋め込まれたカードも合わせる（拒否の検査が、カードの写し忘れでなく中身の検査で落ちるように）"""
    c=read(d/'card.json');c.update(kw);(d/'card.json').write_text(json.dumps(c))
    if (d/'check.json').exists():
        k=read(d/'check.json');assert 'card' in k;k['card']=c;(d/'check.json').write_text(json.dumps(k))
    return c


def rejected(d,card,fixed):
    """拒否されたら理由の文字列（空にならない）、通ってしまったら False"""
    try:verify.verify_case(d,card,fixed);return False
    except (AssertionError,KeyError,ValueError,TypeError) as e:return ('%s: %s'%(type(e).__name__,e))[:300]


def write_stream(d,name,key,rows):
    data=b''.join((json.dumps(r,allow_nan=False)+'\n').encode() for r in rows)
    with lzma.open(d/name,'wb') as f:f.write(data)
    m=read(d/'s1_probe_manifest.json')
    m[key]=dict(m[key],uncompressed_bytes=len(data),uncompressed_sha256=hashlib.sha256(data).hexdigest(),compressed_bytes=(d/name).stat().st_size)
    if key=='control_stream':m['control_rows']=len(rows);m[key]['rows']=len(rows)
    (d/'s1_probe_manifest.json').write_text(json.dumps(m))


def recheck(d):
    """Hostの規則検査で s1_check.json を書き直す。戻り値は拒んだ理由（通れば None）"""
    try:p=s1_check(d)
    except (AssertionError,KeyError,ValueError,TypeError) as e:return ('%s: %s'%(type(e).__name__,e))[:300]
    (d/'s1_check.json').write_text(json.dumps(p));return None


def rewrite_output(r,turn):
    """deploy の出力（last_action_obs[0]・dstDir の水平の向き）を、自機MWSの無い行の turn の値へそろえる（s1_check の expected_az と同じ式、PD2探索の test_check と同じ）"""
    delta=r['turn_table'][turn];direction=[math.cos(delta)*a+math.sin(delta)*b for a,b in zip(*r['body_basis'])]
    az=math.atan2(direction[1],direction[0]);r['last_action_obs'][0]=az
    h=math.hypot(r['dstDir'][0],r['dstDir'][1]);r['dstDir']=[h*math.cos(az),h*math.sin(az),r['dstDir'][2]]


def to_lc(d,lc_flags,tamper=None,control_tamper=None):
    """写し d（LF の実記録）を LC の記録へ（docstring (2)）。戻り値は (当てはめの数, Hostの規則検査が拒んだ理由〈通れば None〉)。"""
    orig,rows,rn,nn,counts=TV.compose(d,TV.ALL)
    for o,r in zip(orig,rows):
        if r['applied_action']['turn']!=o['applied_action']['turn']:
            assert r['decision']['pd']['applied'] and not r['input']['own_mws'];rewrite_output(r,r['applied_action']['turn']);counts['turn_rewritten']=counts.get('turn_rewritten',0)+1
    if tamper:tamper(rows)
    write_stream(d,'s1_legal.jsonl.xz','stream',rows)
    if control_tamper:
        cr=list(TV.rows_of(d/'evf_control.jsonl.xz'));control_tamper(cr);write_stream(d,'evf_control.jsonl.xz','control_stream',cr)
    set_flags(d,lc_flags);set_card(d,variant='LC')
    return dict(counts),recheck(d)


def first(rows,pred):return next(r for r in rows if pred(r))


def e2_undo(rows):
    r=first(rows,lambda r:r['decision']['e1']['applied'] and r['decision']['e1']['nn_target']!=r['decision']['e1']['applied_target']);r['applied_action']['target']=r['decision']['e1']['nn_target']


def e2_missing(rows):first(rows,lambda r:r['decision']['e1']['applied'])['decision'].pop('e1')


def pd_undo(rows):
    r=first(rows,lambda r:r['decision']['pd']['applied'] and r['decision']['pd']['applied_turn']!=r['decision']['pd']['nn_turn'])
    r['applied_action']['turn']=r['decision']['pd']['nn_turn'];r['decision']['applied_turn']=r['decision']['pd']['nn_turn']


def pd_missing(rows):first(rows,lambda r:r['decision']['pd']['applied'])['decision'].pop('pd')


def rc_undo(rows):
    r=first(rows,lambda r:r['decision']['rc']['applied']);r['applied_action']['shotThreshold']=r['decision']['rc']['nn_threshold']


def rc_missing(rows):first(rows,lambda r:r['decision']['rc']['applied'])['decision'].pop('rc')


def control_at_deploy(cr):
    r=next(r for r in cr if r['record']['kind']=='deploy_tick');r['record'].update(applied=True,reason=evf_verify.REASON_APPLIED)


def control_shift(cr):
    r=next(r for r in cr if r['record']['applied']);r['record']['dst_dir'][0]+=1e-9


def control_relabel(cr):
    r=next(r for r in cr if r['record']['kind']=='update');r['record']['kind']='early_first'


TAMPER={'E2 target undone':(e2_undo,None),'e1 record missing':(e2_missing,None),'PD turn undone':(pd_undo,None),'pd record missing':(pd_missing,None),
        'RC threshold undone':(rc_undo,None),'rc record missing':(rc_missing,None),'EVF applied at a deploy tick':(None,control_at_deploy),'EVF direction off by 1e-9':(None,control_shift),'EVF kind relabelled (update as early_first)':(None,control_relabel)}


def main():
    fixed=read(HERE/'source_manifest.json');lc_flags={k:v for k,v in fixed['LC']['arms']['LC']['flags'].items() if k!='STRIKERS'}
    out=dict(l2=[],lc=[],rejections={},rule_check_rejections={},hunter_pins={})
    if SCRATCH.exists():shutil.rmtree(SCRATCH)
    SCRATCH.mkdir(parents=True)
    # (1) L2：EVF探索の L2 の G
    for o in ('BMR','B26','A25','HS3','HK2'):
        m,=evf_cases(lambda c,o=o:c['variant']=='L2' and c['block']=='G' and c['opponent']==o,1)
        d=copy_case(m,'l2_'+m.name);set_flags(d,{});card=read(d/'card.json')
        c,p,size,sec=verify.verify_case(d,card,fixed)
        assert not any(k.startswith(('e2_','pd_','rc_')) for k in p['rules']) and p['rules']['evf_rows']==0
        out['l2'].append(dict(case=m.name,opponent=o,records=p['records'],bytes=size))
    # (2) LC：EVF探索の LF（G の4相手と H）
    for o,block in (('BMR','G'),('B26','G'),('A25','G'),('HS3','G'),('L2','H')):
        m,=evf_cases(lambda c,o=o,b=block:c['variant']=='LF' and c['block']==b and c['opponent']==o,1)
        d=copy_case(m,'lc_'+m.name);counts,err=to_lc(d,lc_flags);assert err is None,(m.name,err)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed);r=p['rules']
        assert r['e2_records']==r['pd_records']==r['rc_records']==p['records'] and r['e2_applied']==counts.get('e2',0) and r['pd_applied']==counts.get('pd',0),(m.name,counts)
        out['lc'].append(dict(case=m.name,opponent=o,block=block,records=p['records'],bytes=size,e2_applied=r['e2_applied'],pd_applied=r['pd_applied'],rc_applied=r['rc_applied'],
                              evf_rows=r['evf_rows'],evf_early_applied=r['evf_early_applied'],compose_counts=counts))
    for k in ('e2_applied','pd_applied','rc_applied','evf_rows'):assert sum(x[k] for x in out['lc'])>0,k
    # (3) 拒否
    R=out['rejections'];base=SCRATCH/('lc_'+out['lc'][0]['case']);l2b=SCRATCH/('l2_'+out['l2'][0]['case'])   # どちらも BMR
    nnb=SCRATCH/('lc_'+out['lc'][1]['case'])   # B26（NNの相手）
    d=copy_case(base,'x_opp_bytes');b=read(d/'opponent_binding.json');n=sorted(b['members_sha256'])[0];b['members_sha256'][n]='0'*64
    (d/'opponent_binding.json').write_text(json.dumps(b));R['opponent bytes changed']=rejected(d,read(d/'card.json'),fixed)
    d=copy_case(base,'x_opp_swap');R['BMR record as HS3']=rejected(d,set_card(d,opponent='HS3'),fixed)
    d=copy_case(l2b,'x_l2_as_lc');R['L2 record as LC']=rejected(d,set_card(d,variant='LC'),fixed)
    d=copy_case(base,'x_lc_as_l2');R['LC record as L2']=rejected(d,set_card(d,variant='L2'),fixed)
    d=copy_case(nnb,'x_bmr_config');b=read(d/'opponent_binding.json')
    (d/'opponent_binding.json').write_text(json.dumps(dict(b,opponent='BMR',members_sha256=read(HERE/'lc_opponents.json')['members_sha256']['BMR'])))
    R['NN opponent record as BMR']=rejected(d,set_card(d,opponent='BMR'),fixed)
    # 規則の記録の改変：LF の実記録（B26）から当てはめ直し、改変した行を書く。Host の s1_check が拒み、改ざん前の s1_check.json の写しも verify_case が拒む
    src,=evf_cases(lambda c:c['variant']=='LF' and c['block']=='G' and c['opponent']=='B26',1)
    good=copy_case(src,'x_good');_,err=to_lc(good,lc_flags);assert err is None,err
    for label,(t,ct) in TAMPER.items():
        d=copy_case(src,'x_'+label.replace(' ','_'));_,err=to_lc(d,lc_flags,t,ct)
        assert err is not None,('s1_check accepted a tampered copy',label)
        out['rule_check_rejections'][label]=err
        shutil.copyfile(good/'s1_check.json',d/'s1_check.json')
        R[label+' (old s1_check.json)']=rejected(d,read(d/'card.json'),fixed)
    assert all(R.values()),{k:v for k,v in R.items() if not v}
    # 相手のmemberの照合（全相手、腕によらない）
    for o in ('HS3','HK2','BMR','B26','A25'):
        out['hunter_pins'][o]=verify.opponent_pins(dict(opponent=o,block='G',variant='LC'),fixed)==verify.opponent_pins(dict(opponent=o,block='G',variant='L2'),fixed)
    assert all(out['hunter_pins'].values())
    out['status']='passed';out['source_cases']=str(EVF.relative_to(ROOT))
    save(HERE/'check_test.json',out)
    print(json.dumps(dict(status='passed',l2=len(out['l2']),lc=len(out['lc']),rejections=len(R),rule_check_rejections=len(out['rule_check_rejections']),
        lc_counts=[(x['opponent'],x['e2_applied'],x['pd_applied'],x['rc_applied'],x['evf_early_applied']) for x in out['lc']]),ensure_ascii=False))


if __name__=='__main__':main()
