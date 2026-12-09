"""HG探索の verify_case（verify.py）を、Kaggleの実記録で確かめる（Hostのみ、新しい対戦0）。stdlibのみ。出力 check_test.json（local_checks.json が参照する）。
RC追試の test_check と同じ組み立てで、記録を RC探索（experiments/2026-12-06_rc-exploration）の L2 の実記録（速攻型 HS3・HK2 を含む5相手、opponent_binding.json あり）にし、
当てはめる規則を RC から HG に替えたもの。
(1) L2：RC探索の Gブロックの L2 の記録（5相手×1）。外部trace（s1_probe）は HG の定数の名前を持たないので、写しの s1_probe_manifest.json の arm_flags にだけ
    RAID_GUARD を値 None で足す（L2の値と同じ）。Kaggle側の s1_check.json は、この dir の s1_check（L2 は hg_verify の L2）で書き直す。verify_case が通り、hg・g2 の数えが0。
(2) HGL：(1) の写しに、HG をこの検査の中で当てはめた記録を作り、verify_case が通る。当てはめは hg-source の test_verify.apply_hg
    （引き金は独立に書いた再計算と hg_reference の一致を確かめて使う。630秒より前の働いている行は L1 を当て、働いている行は G2H の高度保持の pitch）。
    deploy が実際に使った pitch（last_action_obs[1]）と、turn が変わった行の向き（last_action_obs[0]・dstDir）は、当てはめた値にそろえる（align_deploy）。
    H：L2探索の H の記録（相手 Q1）を、相手を L2 とした写し（opponent_binding.json は L2 の凍結member）へ HG を当てはめたもの（並び順で最初の、引き金が働く試合）。
(3) 拒否：相手のbytesの食い違い、腕・相手の取り違え、HG の記録の改変（引き金の時刻を変える、働いていない行で pitch を変える、働いている行の高度保持を外す、
    hg の記録の欠け、630秒より前の L1 を外す、高度保持を別の高度へ）。どれも Hostの規則検査（s1_check）自身が拒み、Kaggle側の s1_check.json を改ざん前のものにした写しも
    verify_case が拒むことを確かめる。
(4) 先頭jobの関門の値（verify.mechanism_values と judge.mechanism_check）を、(2) の HGL の記録の規則の集計で計算する。"""
import copy,hashlib,importlib.util,json,lzma,math,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import verify
from common import read,save,sha
sys.path.insert(0,str(HERE/'helpers'))
from s1_check import verify as s1_check
_spec=importlib.util.spec_from_file_location('hg_source_test_verify',ROOT/'experiments/2026-12-08_hg-source/test_verify.py')
HV=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(HV)   # apply_hg（HGの当てはめ）だけを使う。hg_reference・hg_verify は helpers と同じbytes（test_projection が照合）
SCRATCH=Path('/private/tmp/claude-501/s/948434886420/scratchpad/hge_check_test')
RCE='experiments/2026-12-06_rc-exploration'


def roots(run):
    return [Path(read(f)['output_root'])/'matches' for f in sorted((ROOT/run/'accepted').glob('*.json'))]


def find(run,pred,limit):
    got=[]
    for r in roots(run):
        for m in sorted(r.iterdir()):
            if pred(read(m/'card.json')):got.append(m)
            if len(got)>=limit:return got
    raise AssertionError((run,len(got)))


def copy_case(src,name):
    d=SCRATCH/name
    if d.exists():shutil.rmtree(d)
    shutil.copytree(src,d);return d


def set_flags(d,hg_on):
    m=read(d/'s1_probe_manifest.json')
    for v in m['modules'].values():
        assert 'RAID_GUARD' not in v['arm_flags'] or v['arm_flags']['RAID_GUARD'] in (None,True)
        v['arm_flags']['RAID_GUARD']=True if hg_on else None
    (d/'s1_probe_manifest.json').write_text(json.dumps(m))


def set_card(d,**kw):
    c=read(d/'card.json');c.update(kw);(d/'card.json').write_text(json.dumps(c))
    if (d/'check.json').exists():
        k=read(d/'check.json');assert 'card' in k;k['card']=c;(d/'check.json').write_text(json.dumps(k))
    return c


def rejected(d,card,fixed):
    try:verify.verify_case(d,card,fixed);return False
    except (AssertionError,KeyError,ValueError,TypeError) as e:return ('%s: %s'%(type(e).__name__,e))[:300]


def read_rows(d):
    with lzma.open(d/'s1_legal.jsonl.xz','rt') as f:return [json.loads(l) for l in f]


def write_rows(d,rows):
    data=b''.join((json.dumps(r,allow_nan=False)+'\n').encode() for r in rows)
    with lzma.open(d/'s1_legal.jsonl.xz','wb') as f:f.write(data)
    m=read(d/'s1_probe_manifest.json')
    m['stream']=dict(m['stream'],uncompressed_bytes=len(data),uncompressed_sha256=hashlib.sha256(data).hexdigest(),compressed_bytes=(d/'s1_legal.jsonl.xz').stat().st_size)
    (d/'s1_probe_manifest.json').write_text(json.dumps(m))


def align_deploy(rows):
    """deploy が実際に使った pitch を、当てはめた pitch の表の値にそろえる。630秒より前の L1 で turn が変わった行（自機MWSの無い行）は、
    deploy が向けた方位（last_action_obs[0]）と dstDir の水平の向きを、機体基準の turn 表の値から作る（s1_check と同じ式。記録と deploy の出力がそろった形）"""
    for r in rows:
        r['last_action_obs'][1]=r['pitch_table'][r['applied_action']['pitch']]
        if r['applied_action']['turn']!=r['nn_action']['turn']:
            assert not r['input'].get('own_mws')
            delta=r['turn_table'][r['applied_action']['turn']];direction=[math.cos(delta)*a+math.sin(delta)*b for a,b in zip(*r['body_basis'])]
            az=math.atan2(direction[1],direction[0]);r['last_action_obs'][0]=az
            h=math.hypot(r['dstDir'][0],r['dstDir'][1]);r['dstDir'][0]=h*math.cos(az);r['dstDir'][1]=h*math.sin(az)


def to_hgl(d,tamper=None):
    """写し d の s1_legal を HGL の記録へ。戻り値は (当てはめの数え, Hostの規則検査 s1_check が拒んだ理由〈通れば None〉)。"""
    rows,stats=HV.apply_hg(read_rows(d))[:2]
    if tamper:tamper(rows)
    align_deploy(rows);write_rows(d,rows)
    set_flags(d,True);set_card(d,variant='HGL')
    try:p=s1_check(d);err=None
    except AssertionError as e:p=None;err=('AssertionError: %s'%(e,))[:300]
    if p is not None:(d/'s1_check.json').write_text(json.dumps(p))
    return stats,err


def main():
    fixed=read(HERE/'source_manifest.json');l2_pins=fixed['HG']['arms']['L2']['members_sha256']
    out=dict(l2=[],hgl=[],rejections={},rule_check_rejections={})
    if SCRATCH.exists():shutil.rmtree(SCRATCH)
    SCRATCH.mkdir(parents=True)
    # (1) L2：RC探索の Gブロックの L2（5相手×1、速攻型は引き金が働く記録を選ぶ）
    for o in ('HS3','HK2','BMR','B26','A25'):
        def pred(c,o=o):return c['variant']=='L2' and c['opponent']==o and c['block']=='G'
        for m in find(RCE,pred,6):
            if o not in ('HS3','HK2') or any(h['active'] for h in HV.indep_trigger(read_rows(m))):break
        else:raise AssertionError(('no triggered record',o))
        d=copy_case(m,'l2_'+m.name);set_flags(d,False)
        (d/'s1_check.json').write_text(json.dumps(s1_check(d)))   # RC探索の Kaggle側の検査票は l2_verify の出力。この dir の s1_check（hg_verify の L2）で書き直す
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
        r=p['rules'];assert r['hg_records']==r['g2_records']==0 and r['hg_triggered'] is False
        out['l2'].append(dict(case=m.name,opponent=o,records=p['records'],bytes=size,would_trigger=r['would_trigger']))
    # (2) HGL：(1) の写しへ HG を当てはめる
    g=[]
    for x in out['l2']:
        d=copy_case(SCRATCH/('l2_'+x['case']),'hgl_'+x['case']);stats,err=to_hgl(d);assert err is None,(x['case'],err)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
        r=p['rules'];assert r['hg_records']==p['records'] and r['hg_active_rows']==stats['active_rows'] and r['g2_applied']==stats['hold_rows'],(x['case'],r,stats)
        assert r['hg_triggered']==x['would_trigger']
        g.append((x['opponent'],r))
        out['hgl'].append(dict(case=x['case'],opponent=x['opponent'],records=p['records'],triggered=r['hg_triggered'],trigger_time=r['hg_trigger_time'],
                               active_rows=r['hg_active_rows'],early_l1_applied=r['hg_l1_early_applied'],hold_rows=r['g2_applied']))
    assert any(x['triggered'] for x in out['hgl']) and sum(x['early_l1_applied'] for x in out['hgl'])>0 and sum(x['hold_rows'] for x in out['hgl'])>0
    # H：L2探索の H（相手 Q1、同じR0系）を相手 L2 として、並び順で最初の引き金が働く試合
    skipped=[]
    for m in find('experiments/2026-11-27_l2-exploration',lambda c:c['variant']=='L2' and c['block']=='H',12):
        if any(h['active'] for h in HV.indep_trigger(read_rows(m))):break
        skipped.append(m.name)
    else:raise AssertionError('no H record with the trigger in the first 12')
    d=copy_case(m,'hgl_H_'+m.name);(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='L2',members_sha256=l2_pins)));set_flags(d,False)
    m2=read(d/'s1_probe_manifest.json')   # L2探索の外部traceは E1 以降の旗の名前を持たない。足りない名前だけを値 None で足す（L2 の値と同じ）
    for v in m2['modules'].values():
        for k in verify.ARM_FLAGS:
            if k not in v['arm_flags']:assert fixed['HG']['arms']['L2']['flags'].get(k) is None,k;v['arm_flags'][k]=None
    (d/'s1_probe_manifest.json').write_text(json.dumps(m2))
    stats,err=to_hgl(d);assert err is None,err
    card=set_card(d,opponent='L2',card_id=read(d/'card.json')['card_id'].replace('_Q1_','_L2_'))
    c,p,size,sec=verify.verify_case(d,card,fixed);assert p['rules']['hg_triggered'] and card['block']=='H'
    out['h_records_skipped_without_trigger']=skipped
    out['hgl'].append(dict(case=m.name,opponent='L2 (H, the Q1 record relabelled)',records=p['records'],triggered=True,hold_rows=p['rules']['g2_applied']))
    # (4) 先頭jobの関門の値（この5試合だけの値。判定に使わない）
    mech=verify.mechanism_values(g);out['mechanism_on_these_records']=dict(mech,parts=verify.hg_judge.mechanism_check(mech))
    # (3) 拒否
    hs=SCRATCH/('hgl_'+out['l2'][0]['case']);l2c=SCRATCH/('l2_'+out['l2'][0]['case']);nn=SCRATCH/('l2_'+out['l2'][3]['case'])
    card=read(nn/'card.json');good=read(nn/'opponent_binding.json')
    bad=dict(good,members_sha256=dict(good['members_sha256'],**{'model.pth':'0'*64}));(nn/'opponent_binding.json').write_text(json.dumps(bad))
    out['rejections']['opponent bytes mismatch']=rejected(nn,card,fixed);(nn/'opponent_binding.json').write_text(json.dumps(good))
    assert verify.verify_case(nn,card,fixed)
    c=set_card(hs,opponent='HK2');out['rejections']['HS3 record labelled HK2']=rejected(hs,c,fixed);set_card(hs,opponent='HS3')
    c=set_card(l2c,variant='HGL');out['rejections']['L2 record labelled HGL']=rejected(l2c,c,fixed);set_card(l2c,variant='L2')
    c=set_card(hs,variant='L2');out['rejections']['HGL record labelled L2']=rejected(hs,c,fixed);set_card(hs,variant='HGL')
    assert verify.verify_case(hs,read(hs/'card.json'),fixed) and verify.verify_case(l2c,read(l2c/'card.json'),fixed)
    act=lambda r:r['decision']['hg']['active']
    def first(rs,cond):
        r=next((r for r in rs if cond(r)),None);assert r is not None;return r
    def shift_trigger(rs):
        for r in rs:
            if act(r):r['decision']['hg']['trigger_time']=float(r['decision']['hg']['trigger_time'])+3.
    def pitch_inactive(rs):
        r=first(rs,lambda r:not act(r));r['applied_action']['pitch']=(r['applied_action']['pitch']+1)%len(r['pitch_table'])
    def drop_hold(rs):
        r=first(rs,lambda r:act(r) and r['decision']['g2']['applied'] and r['applied_action']['pitch']!=r['nn_action']['pitch'])
        r['decision']['g2'].update(applied=False,applied_pitch=r['nn_action']['pitch'],reason='not the guard');r['applied_action']['pitch']=r['nn_action']['pitch']
    def missing(rs):rs[len(rs)//2]['decision'].pop('hg')
    def drop_early(rs):
        r=first(rs,lambda r:act(r) and float(r['input']['t'])<630. and r['decision']['l1'].get('applied') and r['applied_action']['turn']!=r['decision']['l1']['nn_turn'])
        r['applied_action']['turn']=r['decision']['l1']['nn_turn'];r['decision']['applied_turn']=r['decision']['l1']['nn_turn']
        r['decision']['l1'].update(applied_turn=r['decision']['l1']['nn_turn'])
    def other_altitude(rs):
        r=first(rs,lambda r:act(r) and r['decision']['g2']['applied'])
        v=(r['applied_action']['pitch']+1)%len(r['pitch_table']);r['applied_action']['pitch']=v;r['decision']['g2']['applied_pitch']=v
    def active_on_l2_rows(rs):
        r=first(rs,lambda r:not act(r));r['decision']['hg']['active']=True
    for name,fn in (('trigger time shifted by 3 s',shift_trigger),('pitch changed on a row where HG is not active',pitch_inactive),
                    ('altitude hold dropped on an active guard row',drop_hold),('hg record missing',missing),
                    ('early L1 turn dropped before 630 s',drop_early),('hold pitch moved off the G2H command',other_altitude),
                    ('inactive row recorded as active',active_on_l2_rows)):
        d=copy_case(l2c,'hgl_tampered_'+fn.__name__);_,err=to_hgl(d,tamper=fn);assert err,(name,'s1_check accepted the tampered record')
        out['rule_check_rejections'][name]=err
        (d/'s1_check.json').write_bytes((hs/'s1_check.json').read_bytes())
        out['rejections'][name]=rejected(d,read(d/'card.json'),fixed)
    assert all(out['rejections'].values()),out['rejections']
    assert verify.opponent_pins(dict(opponent='L2',block='H',variant='HGL'),fixed)==l2_pins
    for bad in (dict(opponent='L2',block='G',variant='HGL'),dict(opponent='L2',block='H',variant='L2'),dict(opponent='Q1',block='H',variant='HGL')):
        try:verify.opponent_pins(bad,fixed);raise AssertionError(bad)
        except AssertionError as e:
            if e.args and e.args[0]==bad:raise
    out['status']='passed'
    out['note']=('RC探索の L2 の実記録は外部traceが RAID_GUARD の名前を持たないため、写しの arm_flags にだけ値を足した（L2は None、HGLは True）。'
                 'HGLの記録は実記録へ HG をこの検査の中で当てはめたもの（軌跡は変わらない。Kaggleでの実動作は先頭jobで確かめる）。deploy の pitch は当てはめた値へそろえた。'
                 'H は L2探索の H（相手 Q1、同じR0系）の記録を相手 L2 として写したもの。')
    out['files_sha256']={n:sha(ROOT/'experiments/2026-12-08_hg-source'/n) for n in ('test_verify.py','verify/hg_verify.py','verify/hg_reference.py')}
    save(HERE/'check_test.json',out);print(json.dumps(dict(status='passed',l2=len(out['l2']),hgl=len(out['hgl']),rejections=len(out['rejections']),
        hold=[x['hold_rows'] for x in out['hgl']],mechanism=out['mechanism_on_these_records'])))

if __name__=='__main__':main()
