"""EV1探索の verify_case（verify.py）を、Kaggleの実記録で確かめる（Hostのみ、新しい対戦0）。stdlibのみ。出力 check_test.json（local_checks.json が参照する）。
(1) L2×BMR：V3の実記録（L2 × BMR、2試合）。V3は opponent_binding.json を残していないので、写しへ凍結したBMRのmemberを書く。
    V3の外部trace（s1_probe）は EV1 の旗の名前を持たないので、写しの s1_probe_manifest.json の arm_flags にだけ EVASION_TOWARD_NOSE=None を足す（L2の値と同じ）。
    相手の設定（配布BenchMarkの Random）・NNの数（1）・規則の全行再計算（l2_verify）が通り、EV1の集計が無い。
(2) L2×B26・A25（NNの相手）：L2探索（11/27）の実記録（各1試合）。opponent_binding.json を写しへ書き、arm_flags に E1 以降の旗の名前（値 None）を足す。
    相手のbytes・相手の設定・NNの数（2）・NN行動の再生・規則の全行再計算が通る。
(3) EVL：上の(1)(2)の写しに、EV1をこの検査の中で当てはめた記録（s1_legal の ev1 の記録・turn・applied_turn、EV1で turn が変わった行は
    deployが向けた方位 last_action_obs[0] と dstDir を evasion_turnTable の差だけ回したもの）を作り、カードを EVL、arm_flags の EVASION_TOWARD_NOSE を True、
    s1_probe_manifest の stream の証明を書き直し、s1_check.json を Host の再計算で書き直したもの。verify_case が通り、EV1が当たった行が0より多い。
    H：L2探索の H の記録（相手 Q1）を、相手を L2 とした写し（opponent_binding.json は L2 の凍結member）へ EV1 を当てはめたもの。
(4) 拒否：相手のbytesの食い違い、相手の取り違え（BMRの記録を HS3 として）、腕の取り違え（L2の記録を EVL、EVLの記録を L2 として）、
    BMRの設定の食い違い（NNの相手の記録を BMR として）、EV1で turn を変えたのに deploy の方位を書き直していない記録、EV1の記録の改変。
速攻型（HS3・HK2）のL2・EVLの実記録は無いので、相手のmemberの照合（opponent_pins）だけを単体で確かめる（T1探索の準備の test_check と同じ照合の式）。"""
import copy,hashlib,json,lzma,math,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import verify
from common import read,save,sha
sys.path.insert(0,str(HERE/'helpers'))
import ev1_reference as ev1
from s1_check import verify as s1_check
SCRATCH=Path('/private/tmp/claude-501/s/948434886420/scratchpad/ev1e_check_test')
NEW_FLAGS=('ESCORT_RANGE_HOLD','STRIKER_CLOSING_DISCIPLINE','ESCORT_RANGE_BY_ALTITUDE','STRIKER_HOLD_ALTITUDE_M','GUARD_HOLD_ALTITUDE_M','STRIKER_THREAT_DESCENT','EVASION_TOWARD_NOSE')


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


def set_flags(d,value):
    m=read(d/'s1_probe_manifest.json')
    for v in m['modules'].values():
        for k in NEW_FLAGS:
            if k not in v['arm_flags']:v['arm_flags'][k]=None
        v['arm_flags']['EVASION_TOWARD_NOSE']=value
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


def ang(x):return math.atan2(math.sin(x),math.cos(x))


def to_evl(d,move_deploy=True,tamper=None):
    """写し d の s1_legal を EVL の記録へ（docstring (3)）。戻り値は EV1 が当たった行・turn が変わった行の数。"""
    lines=[]
    with lzma.open(d/'s1_legal.jsonl.xz','rt') as f:rs=[json.loads(l) for l in f]
    applied_n=changed_n=0
    for r in rs:
        dec=r['decision'];act=r['applied_action'];before=act['turn'];assert dec['applied_turn']==before and 'ev1' not in dec
        got=ev1.decide(r['mws_directions'],r['body_yaw'],before,r['evasion_turn_table'])
        dec['ev1']=dict(applied=got['applied'],nn_turn=before,applied_turn=got['applied_turn'],away=got['away'],tracks=got['tracks'],reason=got['reason'])
        if got['applied']:
            applied_n+=1;new=got['applied_turn']
            if new!=before:
                changed_n+=1
                if move_deploy:
                    delta=r['evasion_turn_table'][new]-r['evasion_turn_table'][before]
                    r['last_action_obs'][0]=ang(r['last_action_obs'][0]+delta)
                    x,y,z=r['dstDir'];r['dstDir']=[x*math.cos(delta)-y*math.sin(delta),x*math.sin(delta)+y*math.cos(delta),z]
            act['turn']=new;dec['applied_turn']=new
    if tamper:tamper(rs)
    data=b''.join((json.dumps(r,allow_nan=False)+'\n').encode() for r in rs)
    with lzma.open(d/'s1_legal.jsonl.xz','wb') as f:f.write(data)
    m=read(d/'s1_probe_manifest.json')
    m['stream']=dict(m['stream'],uncompressed_bytes=len(data),uncompressed_sha256=hashlib.sha256(data).hexdigest(),compressed_bytes=(d/'s1_legal.jsonl.xz').stat().st_size)
    (d/'s1_probe_manifest.json').write_text(json.dumps(m))
    set_flags(d,True);set_card(d,variant='EVL')
    try:p=s1_check(d)
    except AssertionError:p=None
    if p is not None:(d/'s1_check.json').write_text(json.dumps(p))
    return applied_n,changed_n


def main():
    fixed=read(HERE/'source_manifest.json');bmr_pins=read(HERE/'ev1_opponents.json')['members_sha256']['BMR'];slow=fixed['EV1']['base']['spec']['bindings']['opponents']
    l2_pins=fixed['EV1']['arms']['L2']['members_sha256']
    out=dict(l2=[],evl=[],rejections={},hunter_pins={})
    # (1) L2×BMR：V3
    for m in find('experiments/2026-12-05_v3-screen',lambda c:c['variant']=='L2' and c['opponent']=='BMR',2):
        d=copy_case(m,'l2_'+m.name);(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='BMR',members_sha256=bmr_pins)));set_flags(d,None)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
        assert not any(k.startswith('ev1_') for k in p['rules'])
        out['l2'].append(dict(case=m.name,opponent='BMR',records=p['records'],bytes=size))
    # (2) L2×B26・A25：L2探索
    for o in ('B26','A25'):
        m,=find('experiments/2026-11-27_l2-exploration',lambda c,o=o:c['variant']=='L2' and c['opponent']==o and c['block']=='G',1)
        d=copy_case(m,'l2_'+m.name);(d/'opponent_binding.json').write_text(json.dumps(dict(opponent=o,members_sha256=slow[o]['members_sha256'])));set_flags(d,None)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
        out['l2'].append(dict(case=m.name,opponent=o,records=p['records'],bytes=size))
    # (3) EVL：(1)(2) の写しへ EV1 を当てはめる。H は L2探索の H（相手 Q1）を相手 L2 として
    for x in list(out['l2']):
        d=copy_case(SCRATCH/('l2_'+x['case']),'evl_'+x['case']);a,ch=to_evl(d)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
        assert p['rules']['ev1_applied']==a>0 and p['rules']['ev1_changed']==ch and p['rules']['ev1_records']==p['records'],(x['case'],p['rules'])
        out['evl'].append(dict(case=x['case'],opponent=x['opponent'],records=p['records'],ev1_applied=a,ev1_changed=ch,actual_turn_changes=p['actual_turn_changes']))
    m,=find('experiments/2026-11-27_l2-exploration',lambda c:c['variant']=='L2' and c['block']=='H',1)
    d=copy_case(m,'evl_H_'+m.name);(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='L2',members_sha256=l2_pins)));set_flags(d,None)
    a,ch=to_evl(d);card=set_card(d,opponent='L2',card_id=read(d/'card.json')['card_id'].replace('_Q1_','_L2_'))
    c,p,size,sec=verify.verify_case(d,card,fixed)
    assert p['rules']['ev1_applied']==a and card['block']=='H'
    out['evl'].append(dict(case=m.name,opponent='L2 (H, the Q1 record relabelled)',records=p['records'],ev1_applied=a,ev1_changed=ch))
    # (4) 拒否
    bmr_l2=SCRATCH/('l2_'+out['l2'][0]['case']);bmr_evl=SCRATCH/('evl_'+out['l2'][0]['case']);nn_l2=SCRATCH/('l2_'+out['l2'][2]['case'])
    card=read(nn_l2/'card.json');good=read(nn_l2/'opponent_binding.json')
    bad=dict(good,members_sha256=dict(good['members_sha256'],**{'model.pth':'0'*64}));(nn_l2/'opponent_binding.json').write_text(json.dumps(bad))
    out['rejections']['opponent bytes mismatch']=rejected(nn_l2,card,fixed);(nn_l2/'opponent_binding.json').write_text(json.dumps(good))
    assert verify.verify_case(nn_l2,card,fixed)  # 元に戻せば通る
    c=set_card(bmr_evl,opponent='HS3');out['rejections']['BMR record labelled HS3']=rejected(bmr_evl,c,fixed);set_card(bmr_evl,opponent='BMR')
    c=set_card(bmr_l2,variant='EVL');out['rejections']['L2 record labelled EVL']=rejected(bmr_l2,c,fixed);set_card(bmr_l2,variant='L2')
    c=set_card(bmr_evl,variant='L2');out['rejections']['EVL record labelled L2']=rejected(bmr_evl,c,fixed);set_card(bmr_evl,variant='EVL')
    assert verify.verify_case(bmr_evl,read(bmr_evl/'card.json'),fixed) and verify.verify_case(bmr_l2,read(bmr_l2/'card.json'),fixed)
    d=copy_case(nn_l2,'nn_as_bmr');(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='BMR',members_sha256=bmr_pins)))
    c=set_card(d,opponent='BMR');out['rejections']['NN opponent record labelled BMR']=rejected(d,c,fixed)
    # EV1 で turn を変えたのに deploy の方位を変えていない（変えた turn が飛び方へ届いていない）
    d=copy_case(bmr_l2,'evl_not_deployed');to_evl(d,move_deploy=False);s=SCRATCH/('evl_'+out['l2'][0]['case'])
    (d/'s1_check.json').write_bytes((s/'s1_check.json').read_bytes())
    out['rejections']['EV1 turn not reaching the deploy output']=rejected(d,read(d/'card.json'),fixed)
    # EV1 の記録の改変：前から来た行で当てていない（その行は deploy の方位も NN の turn へ戻し、飛び方とは食い違わない形にする。EV1の再計算だけが見つけられる）
    def skip_first(rs):
        r=next(r for r in rs if r['decision']['ev1']['applied'] and r['decision']['ev1']['applied_turn']!=r['decision']['ev1']['nn_turn'])
        a=r['decision']['ev1']['applied_turn'];b=r['decision']['ev1']['nn_turn'];r['decision']['ev1'].update(applied=False,applied_turn=b,reason='missile not from the front')
        r['applied_action']['turn']=b;r['decision']['applied_turn']=b
        delta=r['evasion_turn_table'][b]-r['evasion_turn_table'][a];r['last_action_obs'][0]=ang(r['last_action_obs'][0]+delta)
        x,y,z=r['dstDir'];r['dstDir']=[x*math.cos(delta)-y*math.sin(delta),x*math.sin(delta)+y*math.cos(delta),z]
    d=copy_case(bmr_l2,'evl_skipped');to_evl(d,tamper=skip_first);(d/'s1_check.json').write_bytes((s/'s1_check.json').read_bytes())
    out['rejections']['EV1 record altered (front missile kept)']=rejected(d,read(d/'card.json'),fixed)
    assert all(out['rejections'].values()),out['rejections']
    # 速攻型：相手のmemberの照合だけ（L2・EVLの実記録が無い）
    for o in ('HS3','HK2'):
        pins=verify.opponent_pins(dict(opponent=o,block='G',variant='EVL'),fixed)
        assert pins==fixed['EV1']['opponents'][o]['members_sha256']==read(ROOT/'experiments/2026-12-03_v2-screen/source_manifest.json')['V2']['opponents'][o]['members_sha256']
        out['hunter_pins'][o]=dict(members=len(pins),model_pth=pins.get('model.pth'))
    assert verify.opponent_pins(dict(opponent='L2',block='H',variant='EVL'),fixed)==l2_pins
    for bad in (dict(opponent='L2',block='G',variant='EVL'),dict(opponent='L2',block='H',variant='L2'),dict(opponent='Q1',block='H',variant='EVL')):
        try:verify.opponent_pins(bad,fixed);raise AssertionError(bad)
        except AssertionError as e:
            if e.args and e.args[0]==bad:raise
    out['status']='passed'
    out['note']=('V3・L2探索の実記録は外部traceが EV1 等の旗の名前を持たないため、写しの arm_flags にだけ値を足した（L2は None、EVLは EVASION_TOWARD_NOSE=True）。'
                 'opponent_binding.json が無いため写しへ凍結した相手のmemberを書いた。EVLの記録は実記録へ EV1 をこの検査の中で当てはめたもの（Kaggleでの実動作は先頭jobで確かめる）。'
                 'H は L2探索の H（相手 Q1、同じR0系）の記録を相手 L2 として写したもの。')
    save(HERE/'check_test.json',out);print(json.dumps(dict(status='passed',l2=len(out['l2']),evl=len(out['evl']),rejections=len(out['rejections']),
        evl_applied=[x['ev1_applied'] for x in out['evl']])))

if __name__=='__main__':main()
