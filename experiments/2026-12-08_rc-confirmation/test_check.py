"""RC探索の verify_case（verify.py）を、Kaggleの実記録で確かめる（Hostのみ、新しい対戦0）。stdlibのみ。出力 check_test.json（local_checks.json が参照する）。
PD探索の test_check と同じ組み立てで、当てはめる規則を PD から RC に替えたもの。
(1) L2×BMR：V3の実記録（L2 × BMR、2試合）。V3は opponent_binding.json を残していないので、写しへ凍結したBMRのmemberを書く。
    V3の外部trace（s1_probe）は E1 以降の旗・RCの定数の名前を持たないので、写しの s1_probe_manifest.json の arm_flags にだけその名前を値 None で足す（L2の値と同じ）。
    相手の設定（配布BenchMarkの Random）・NNの数（1）・規則の全行再計算（l2_verify）が通り、RCの集計が無い。
(2) L2×B26・A25（NNの相手）：L2探索（11/27）の実記録（各1試合）。opponent_binding.json を写しへ書き、arm_flags に E1 以降の名前（値 None）を足す。
    相手のbytes・相手の設定・NNの数（2）・NN行動の再生・規則の全行再計算が通る。
(3) RCL：上の(1)(2)の写しに、RCをこの検査の中で当てはめた記録（s1_legal の rc の記録と applied_action の射撃閾値）を作り、
    カードを RCL、arm_flags の SHOT_RANGE_CAP を True、s1_probe_manifest の stream の証明を書き直し、s1_check.json を Host の再計算で書き直したもの。
    verify_case が通り、RCが当たった行が0より多い。当てはめは rc-source の test_verify.apply_rc（RCの判断は rc_reference.decide、標的の RNorm は同じ行の
    NN の入力 friend_enemy_relative から読み、RCが当たり RNorm が .3 を超える実際の発射は「撃たなかった」ことにする〈launch_flag と last_action_obs の標的の欄〉）。
    H：L2探索の H の記録（相手 Q1）を、相手を L2 とした写し（opponent_binding.json は L2 の凍結member）へ RC を当てはめたもの。
(4) 拒否：相手のbytesの食い違い、相手の取り違え（BMRの記録を HS3 として）、腕の取り違え（L2の記録を RCL、RCLの記録を L2 として）、
    BMRの設定の食い違い（NNの相手の記録を BMR として）、RCの記録の改変（当たった行を当たらなかったことにして閾値も戻す、高い標的へ当てる、
    上限を .2 にする、止めるべき発射を残す〈NN の入力の RNorm が .3 を超える行。last_action_obs もそろえる〉、RC の無い行で閾値を変える、
    rc の記録の欠け、RC の行で射撃間隔を変える）。どれも Hostの規則検査（s1_check）自身が拒み、Kaggle側の s1_check.json を改ざん前のものにした写しも
    verify_case が拒むことを確かめる。
速攻型（HS3・HK2）のL2・RCLの実記録は無いので、相手のmemberの照合（opponent_pins）だけを単体で確かめる（PD探索の test_check と同じ照合の式）。"""
import copy,hashlib,importlib.util,json,lzma,math,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import verify
from common import read,save,sha
sys.path.insert(0,str(HERE/'helpers'))
from s1_check import verify as s1_check
_spec=importlib.util.spec_from_file_location('rc_source_test_verify',ROOT/'experiments/2026-12-06_rc-source/test_verify.py')
RV=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(RV)   # apply_rc（RCの当てはめ）だけを使う。rc_reference・rc_verify は helpers と同じbytes（test_projection が照合）
SCRATCH=Path('/private/tmp/claude-501/s/948434886420/scratchpad/rce_check_test')
NEW_FLAGS=('ESCORT_RANGE_HOLD','STRIKER_CLOSING_DISCIPLINE','ESCORT_RANGE_BY_ALTITUDE','STRIKER_HOLD_ALTITUDE_M','GUARD_HOLD_ALTITUDE_M','STRIKER_THREAT_DESCENT',
           'EVASION_TOWARD_NOSE','ESCORT_RANGE_M','EVASION_FAST','POST_LAUNCH_DRAG','SHOT_RANGE_CAP')


def roots(run):
    out=[]
    for f in sorted((ROOT/run/'accepted').glob('*.json')):
        out.append(Path(read(f)['output_root'])/'matches')
    return out


def find(run,pred,limit):
    got=[]
    for r in roots(run):
        for m in sorted(r.iterdir()):
            c=read(m/'card.json')
            if pred(c):got.append(m)
            if len(got)>=limit:return got
    raise AssertionError((run,len(got)))


def copy_case(src,name):
    d=SCRATCH/name
    if d.exists():shutil.rmtree(d)
    shutil.copytree(src,d)
    return d


def set_flags(d,rc_on):
    m=read(d/'s1_probe_manifest.json')
    for v in m['modules'].values():
        for k in NEW_FLAGS:
            if k not in v['arm_flags']:v['arm_flags'][k]=None
        v['arm_flags']['SHOT_RANGE_CAP']=True if rc_on else None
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


def write_rows(d,rows):
    data=b''.join((json.dumps(r,allow_nan=False)+'\n').encode() for r in rows)
    with lzma.open(d/'s1_legal.jsonl.xz','wb') as f:f.write(data)
    m=read(d/'s1_probe_manifest.json')
    m['stream']=dict(m['stream'],uncompressed_bytes=len(data),uncompressed_sha256=hashlib.sha256(data).hexdigest(),compressed_bytes=(d/'s1_legal.jsonl.xz').stat().st_size)
    (d/'s1_probe_manifest.json').write_text(json.dumps(m))


def to_rcl(d,tamper=None):
    """写し d の s1_legal を RCL の記録へ（docstring (3)）。戻り値は (RCが当たった行の数, 止めた発射の数, Hostの規則検査 s1_check が拒んだ理由〈通れば None〉)。"""
    rows,rn,stats=RV.apply_rc(d)
    if tamper:tamper(rows,rn)
    write_rows(d,rows)
    set_flags(d,True);set_card(d,variant='RCL')
    try:p=s1_check(d);err=None
    except AssertionError as e:p=None;err=('AssertionError: %s'%(e,))[:300]
    if p is not None:(d/'s1_check.json').write_text(json.dumps(p))
    return stats['applied'],stats['blocked_launches'],err


def main():
    fixed=read(HERE/'source_manifest.json');bmr_pins=read(HERE/'rc_opponents.json')['members_sha256']['BMR'];slow=fixed['RC']['base']['spec']['bindings']['opponents']
    l2_pins=fixed['RC']['arms']['L2']['members_sha256']
    out=dict(l2=[],rcl=[],rejections={},rule_check_rejections={},hunter_pins={})
    if SCRATCH.exists():shutil.rmtree(SCRATCH)
    SCRATCH.mkdir(parents=True)
    # (1) L2×BMR：V3
    for m in find('experiments/2026-12-05_v3-screen',lambda c:c['variant']=='L2' and c['opponent']=='BMR',2):
        d=copy_case(m,'l2_'+m.name);(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='BMR',members_sha256=bmr_pins)));set_flags(d,False)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
        assert not any(k.startswith('rc_') for k in p['rules'])
        out['l2'].append(dict(case=m.name,opponent='BMR',records=p['records'],bytes=size))
    # (2) L2×B26・A25：L2探索
    for o in ('B26','A25'):
        m,=find('experiments/2026-11-27_l2-exploration',lambda c,o=o:c['variant']=='L2' and c['opponent']==o and c['block']=='G',1)
        d=copy_case(m,'l2_'+m.name);(d/'opponent_binding.json').write_text(json.dumps(dict(opponent=o,members_sha256=slow[o]['members_sha256'])));set_flags(d,False)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
        out['l2'].append(dict(case=m.name,opponent=o,records=p['records'],bytes=size))
    # (3) RCL：(1)(2) の写しへ RC を当てはめる。H は L2探索の H（相手 Q1）を相手 L2 として
    for x in list(out['l2']):
        d=copy_case(SCRATCH/('l2_'+x['case']),'rcl_'+x['case']);a,bl,err=to_rcl(d);assert err is None,(x['case'],err)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
        r=p['rules'];assert r['rc_applied']==a and r['rc_records']==r['rc_nn_rows']==p['records'] and r['rc_invalid']==0,(x['case'],r)
        out['rcl'].append(dict(case=x['case'],opponent=x['opponent'],records=p['records'],rc_applied=a,rc_blocked_rows=r['rc_blocked_rows'],blocked_launches=bl,
                               rc_high=r['rc_high'],launch_rows_checked=r['launch_rows_checked']))
    assert sum(x['rc_applied'] for x in out['rcl'])>0 and any(x['rc_applied']>0 for x in out['rcl'] if x['opponent'] in ('B26','A25'))
    # H の記録は、並び順で最初の「RC が当たる」試合を使う。飛ばした試合の数を記録する
    skipped_h=[]
    for m in find('experiments/2026-11-27_l2-exploration',lambda c:c['variant']=='L2' and c['block']=='H',8):
        d=copy_case(m,'rcl_H_'+m.name);(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='L2',members_sha256=l2_pins)));set_flags(d,False)
        a,bl,err=to_rcl(d);assert err is None,err
        if a>0:break
        skipped_h.append(m.name);shutil.rmtree(d)
    else:raise AssertionError('no H record with RC rows in the first 8')
    out['h_records_skipped_without_rc_rows']=skipped_h
    card=set_card(d,opponent='L2',card_id=read(d/'card.json')['card_id'].replace('_Q1_','_L2_'))
    c,p,size,sec=verify.verify_case(d,card,fixed)
    assert p['rules']['rc_applied']==a>0 and card['block']=='H'
    out['rcl'].append(dict(case=m.name,opponent='L2 (H, the Q1 record relabelled)',records=p['records'],rc_applied=a,rc_blocked_rows=p['rules']['rc_blocked_rows'],blocked_launches=bl))
    # (4) 拒否
    bmr_l2=SCRATCH/('l2_'+out['l2'][0]['case']);bmr_rcl=SCRATCH/('rcl_'+out['l2'][0]['case']);nn_l2=SCRATCH/('l2_'+out['l2'][2]['case'])
    card=read(nn_l2/'card.json');good=read(nn_l2/'opponent_binding.json')
    bad=dict(good,members_sha256=dict(good['members_sha256'],**{'model.pth':'0'*64}));(nn_l2/'opponent_binding.json').write_text(json.dumps(bad))
    out['rejections']['opponent bytes mismatch']=rejected(nn_l2,card,fixed);(nn_l2/'opponent_binding.json').write_text(json.dumps(good))
    assert verify.verify_case(nn_l2,card,fixed)  # 元に戻せば通る
    c=set_card(bmr_rcl,opponent='HS3');out['rejections']['BMR record labelled HS3']=rejected(bmr_rcl,c,fixed);set_card(bmr_rcl,opponent='BMR')
    c=set_card(bmr_l2,variant='RCL');out['rejections']['L2 record labelled RCL']=rejected(bmr_l2,c,fixed);set_card(bmr_l2,variant='L2')
    c=set_card(bmr_rcl,variant='L2');out['rejections']['RCL record labelled L2']=rejected(bmr_rcl,c,fixed);set_card(bmr_rcl,variant='RCL')
    assert verify.verify_case(bmr_rcl,read(bmr_rcl/'card.json'),fixed) and verify.verify_case(bmr_l2,read(bmr_l2/'card.json'),fixed)
    d=copy_case(nn_l2,'nn_as_bmr');(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='BMR',members_sha256=bmr_pins)))
    c=set_card(d,opponent='BMR');out['rejections']['NN opponent record labelled BMR']=rejected(d,c,fixed)
    # RC の記録の改変は、(1)(2) の記録のうち並び順で最初の、改変に要る行（RCが当たる行・高い標的で NN の閾値が .3 を超える行・
    # RCが当たり NN の入力の標的の RNorm が .3 を超えて撃たなかった行）がそろう記録で行う（どれも記録と deploy の出力はそろえる。
    # RC の再計算・NN との照合・土台の検査だけが見つけられる形）
    ap=lambda r:r['decision']['rc']['applied']
    def suits(d):
        rows,rn,_=RV.apply_rc(d)
        return (any(ap(r) for r in rows) and any(r['decision']['rc']['reason']=='high target' and r['decision']['rc']['nn_threshold']>3 for r in rows)
                and any(ap(r) and not r['launch_flag'] and rn[i][r['applied_action']['target']-1] is not None and rn[i][r['applied_action']['target']-1]>.3+1e-4 for i,r in enumerate(rows)))
    pick=next(x['case'] for x in out['l2'] if suits(SCRATCH/('l2_'+x['case'])))
    base=SCRATCH/('l2_'+pick);s=SCRATCH/('rcl_'+pick);out['tamper_base_case']=pick
    def first(rs,cond):
        r=next((r for r in rs if cond(r)),None);assert r is not None;return r
    def undo(rs,rn):
        r=first(rs,ap);p=r['decision']['rc'];p.update(applied=False,applied_threshold=p['nn_threshold'],reason='threshold within the cap');r['applied_action']['shotThreshold']=p['nn_threshold']
    def high(rs,rn):
        r=first(rs,lambda r:r['decision']['rc']['reason']=='high target' and r['decision']['rc']['nn_threshold']>3)
        r['decision']['rc'].update(applied=True,applied_threshold=3,reason='cap the shot threshold on a low fighter track');r['applied_action']['shotThreshold']=3
    def cap_two(rs,rn):
        r=first(rs,ap);r['decision']['rc']['applied_threshold']=2;r['applied_action']['shotThreshold']=2
    def keep_launch(rs,rn):
        # RCが当たり、NN の入力の標的の RNorm が .3 を超える（撃たなかった）行で、撃ったことにする（launch_flag と last_action_obs をそろえる）
        i=next(i for i,r in enumerate(rs) if ap(r) and not r['launch_flag'] and rn[i][r['applied_action']['target']-1] is not None and rn[i][r['applied_action']['target']-1]>.3+1e-4)
        r=rs[i];tg=r['applied_action']['target'];r['launch_flag']=True;r['last_action_obs'][3]=0.;r['last_action_obs'][3+tg]=1.
    def silent(rs,rn):
        r=first(rs,lambda r:not ap(r) and r['decision']['rc']['reason']=='high target')
        v=(r['applied_action']['shotThreshold']+1)%6;r['applied_action']['shotThreshold']=v;r['decision']['rc']['applied_threshold']=v
    def missing(rs,rn):rs[len(rs)//2]['decision'].pop('rc')
    def interval(rs,rn):
        r=first(rs,ap);r['applied_action']['shotInterval']=(r['applied_action']['shotInterval']+1)%5
    for name,fn in (('RC row undone (threshold restored)',undo),('RC applied to a high target',high),('cap at .2 instead of .3',cap_two),
                    ('launch kept on an RC row with the NN target RNorm above .3 (last_action_obs aligned)',keep_launch),
                    ('threshold changed on a row without RC',silent),('rc record missing',missing),('shot interval changed on an RC row',interval)):
        # Hostの規則検査（s1_check）自身が拒むこと（Kaggleの s1_check.json との食い違いだけで落ちたのでないこと）を確かめ、
        # そのうえで Kaggle側の s1_check.json を改ざん前のものにした写しを verify_case が拒むことも確かめる
        d=copy_case(base,'rcl_tampered_'+fn.__name__);_,_,err=to_rcl(d,tamper=fn);assert err,(name,'s1_check accepted the tampered record')
        out['rule_check_rejections'][name]=err
        (d/'s1_check.json').write_bytes((s/'s1_check.json').read_bytes())
        out['rejections'][name]=rejected(d,read(d/'card.json'),fixed)
    assert all(out['rejections'].values()),out['rejections']
    # 速攻型：相手のmemberの照合だけ（L2・RCLの実記録が無い）
    for o in ('HS3','HK2'):
        pins=verify.opponent_pins(dict(opponent=o,block='G',variant='RCL'),fixed)
        assert pins==fixed['RC']['opponents'][o]['members_sha256']==read(ROOT/'experiments/2026-12-03_v2-screen/source_manifest.json')['V2']['opponents'][o]['members_sha256']
        out['hunter_pins'][o]=dict(members=len(pins),model_pth=pins.get('model.pth'))
    assert verify.opponent_pins(dict(opponent='L2',block='H',variant='RCL'),fixed)==l2_pins
    for bad in (dict(opponent='L2',block='G',variant='RCL'),dict(opponent='L2',block='H',variant='L2'),dict(opponent='Q1',block='H',variant='RCL')):
        try:verify.opponent_pins(bad,fixed);raise AssertionError(bad)
        except AssertionError as e:
            if e.args and e.args[0]==bad:raise
    out['status']='passed'
    out['note']=('V3・L2探索の実記録は外部traceが E1 以降の旗・RCの定数の名前を持たないため、写しの arm_flags にだけ値を足した（L2は None、RCLは SHOT_RANGE_CAP=True）。'
                 'opponent_binding.json が無いため写しへ凍結した相手のmemberを書いた。RCLの記録は実記録へ RC をこの検査の中で当てはめたもの（Kaggleでの実動作は先頭jobで確かめる）。'
                 'RCが当たり NN の入力の標的の RNorm が .3 を超える実際の発射は、撃たなかったことにした（launch_flag と last_action_obs）。'
                 'H は L2探索の H（相手 Q1、同じR0系）の記録を相手 L2 として写したもの（並び順で最初の、RC が当たる試合。飛ばした試合は h_records_skipped_without_rc_rows）。')
    out['files_sha256']={n:sha(ROOT/'experiments/2026-12-06_rc-source'/n) for n in ('test_verify.py','verify/rc_verify.py','verify/rc_reference.py')}
    save(HERE/'check_test.json',out);print(json.dumps(dict(status='passed',l2=len(out['l2']),rcl=len(out['rcl']),rejections=len(out['rejections']),
        rcl_applied=[x['rc_applied'] for x in out['rcl']],blocked_launches=[x['blocked_launches'] for x in out['rcl']])))

if __name__=='__main__':main()
