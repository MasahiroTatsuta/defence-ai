"""E2探索の verify_case（verify.py）を、Kaggleの実記録で確かめる（Hostのみ、新しい対戦0）。stdlibのみ。出力 check_test.json（local_checks.json が参照する）。
EVL探索の test_check と同じ組み立てで、当てはめる規則を EV1 から E2 に替えたもの。
(1) L2×BMR：V3の実記録（L2 × BMR、2試合）。V3は opponent_binding.json を残していないので、写しへ凍結したBMRのmemberを書く。
    V3の外部trace（s1_probe）は E1 以降の旗・E2の定数の名前を持たないので、写しの s1_probe_manifest.json の arm_flags にだけその名前を値 None で足す（L2の値と同じ）。
    相手の設定（配布BenchMarkの Random）・NNの数（1）・規則の全行再計算（l2_verify）が通り、E2の集計が無い。
(2) L2×B26・A25（NNの相手）：L2探索（11/27）の実記録（各1試合）。opponent_binding.json を写しへ書き、arm_flags に E1 以降の名前（値 None）を足す。
    相手のbytes・相手の設定・NNの数（2）・NN行動の再生・規則の全行再計算が通る。
(3) E2L：上の(1)(2)の写しに、E2をこの検査の中で当てはめた記録（s1_legal の e1 の記録〈上限30km〉と applied_action の target）を作り、
    カードを E2L、arm_flags の ESCORT_RANGE_HOLD を True・ESCORT_RANGE_M を 30000.0、s1_probe_manifest の stream の証明を書き直し、
    s1_check.json を Host の再計算で書き直したもの。verify_case が通り、E2が当たった行が0より多い。
    当てはめは s3_reference.decide_escort（adapterと同じ判定）で作る。deploy の出力（標的・発射）は書き直さない（Hostの検査は target の出力を照合しない。
    E2の差し替えが deploy の出力へ届くことは e2-source の test_l2_base.py で確かめた）。
    H：L2探索の H の記録（相手 Q1）を、相手を L2 とした写し（opponent_binding.json は L2 の凍結member）へ E2 を当てはめたもの。
(4) 拒否：相手のbytesの食い違い、相手の取り違え（BMRの記録を HS3 として）、腕の取り違え（L2の記録を E2L、E2Lの記録を L2 として）、
    BMRの設定の食い違い（NNの相手の記録を BMR として）、E2の記録の改変（30km超の相手護衛を残す、30km以内の相手護衛に当てる、上限を40kmと記録する、
    記録と出力の target の食い違い）。
速攻型（HS3・HK2）のL2・E2Lの実記録は無いので、相手のmemberの照合（opponent_pins）だけを単体で確かめる（EVL探索の test_check と同じ照合の式）。"""
import copy,hashlib,json,lzma,math,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import verify
from common import read,save,sha
sys.path.insert(0,str(HERE/'helpers'))
import s3_reference as s3
import verify_reference as vr
from s1_reference import is_escort_track
from s1_check import verify as s1_check
SCRATCH=Path('/private/tmp/claude-501/s/948434886420/scratchpad/e2e_check_test')
NEW_FLAGS=('ESCORT_RANGE_HOLD','STRIKER_CLOSING_DISCIPLINE','ESCORT_RANGE_BY_ALTITUDE','STRIKER_HOLD_ALTITUDE_M','GUARD_HOLD_ALTITUDE_M','STRIKER_THREAT_DESCENT',
           'EVASION_TOWARD_NOSE','ESCORT_RANGE_M')
LIMIT=30000.0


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


def set_flags(d,e2_on):
    m=read(d/'s1_probe_manifest.json')
    for v in m['modules'].values():
        for k in NEW_FLAGS:
            if k not in v['arm_flags']:v['arm_flags'][k]=None
        v['arm_flags']['ESCORT_RANGE_HOLD']=True if e2_on else None
        v['arm_flags']['ESCORT_RANGE_M']=LIMIT if e2_on else None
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


def to_e2l(d,tamper=None):
    """写し d の s1_legal を E2L の記録へ（docstring (3)）。戻り値は E2 が当たった行の数。"""
    with lzma.open(d/'s1_legal.jsonl.xz','rt') as f:rs=[json.loads(l) for l in f]
    applied_n=0
    for r in rs:
        dec=r['decision'];act=r['applied_action'];inp=r['input'];before=act['target'];assert dec['q1']['applied_target']==before and 'e1' not in dec
        me,=[f for f in inp['friends'] if f['name']==inp['own']]
        got=s3.decide_escort(before,dec.get('strikers'),tuple(me['p']),[(tuple(p),tuple(v)) for p,v in inp['enemies']],vr.MAX_ENEMY,is_escort_track,LIMIT)
        dec['e1']=dict(applied=got['applied'],nn_target=before,applied_target=got['applied_target'],range=got['range'],escort_track=got['escort_track'],reason=got['reason'],limit=LIMIT)
        act['target']=got['applied_target'];applied_n+=got['applied']
    if tamper:tamper(rs)
    data=b''.join((json.dumps(r,allow_nan=False)+'\n').encode() for r in rs)
    with lzma.open(d/'s1_legal.jsonl.xz','wb') as f:f.write(data)
    m=read(d/'s1_probe_manifest.json')
    m['stream']=dict(m['stream'],uncompressed_bytes=len(data),uncompressed_sha256=hashlib.sha256(data).hexdigest(),compressed_bytes=(d/'s1_legal.jsonl.xz').stat().st_size)
    (d/'s1_probe_manifest.json').write_text(json.dumps(m))
    set_flags(d,True);set_card(d,variant='E2L')
    try:p=s1_check(d)
    except AssertionError:p=None
    if p is not None:(d/'s1_check.json').write_text(json.dumps(p))
    return applied_n


def main():
    fixed=read(HERE/'source_manifest.json');bmr_pins=read(HERE/'e2_opponents.json')['members_sha256']['BMR'];slow=fixed['E2']['base']['spec']['bindings']['opponents']
    l2_pins=fixed['E2']['arms']['L2']['members_sha256']
    out=dict(l2=[],e2l=[],rejections={},hunter_pins={})
    # (1) L2×BMR：V3
    for m in find('experiments/2026-12-05_v3-screen',lambda c:c['variant']=='L2' and c['opponent']=='BMR',2):
        d=copy_case(m,'l2_'+m.name);(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='BMR',members_sha256=bmr_pins)));set_flags(d,False)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
        assert not any(k.startswith('e2_') for k in p['rules'])
        out['l2'].append(dict(case=m.name,opponent='BMR',records=p['records'],bytes=size))
    # (2) L2×B26・A25：L2探索
    for o in ('B26','A25'):
        m,=find('experiments/2026-11-27_l2-exploration',lambda c,o=o:c['variant']=='L2' and c['opponent']==o and c['block']=='G',1)
        d=copy_case(m,'l2_'+m.name);(d/'opponent_binding.json').write_text(json.dumps(dict(opponent=o,members_sha256=slow[o]['members_sha256'])));set_flags(d,False)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
        out['l2'].append(dict(case=m.name,opponent=o,records=p['records'],bytes=size))
    # (3) E2L：(1)(2) の写しへ E2 を当てはめる。H は L2探索の H（相手 Q1）を相手 L2 として
    for x in list(out['l2']):
        d=copy_case(SCRATCH/('l2_'+x['case']),'e2l_'+x['case']);a=to_e2l(d)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
        assert p['rules']['e2_applied']==a>0 and p['rules']['e2_records']==p['records'] and p['rules']['e2_invalid']==0,(x['case'],p['rules'])
        out['e2l'].append(dict(case=x['case'],opponent=x['opponent'],records=p['records'],e2_applied=a,e2_band_30_40=p['rules']['e2_band_30_40_applied'],
                               e2_kept_within=p['rules']['e2_kept_within']))
    m,=find('experiments/2026-11-27_l2-exploration',lambda c:c['variant']=='L2' and c['block']=='H',1)
    d=copy_case(m,'e2l_H_'+m.name);(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='L2',members_sha256=l2_pins)));set_flags(d,False)
    a=to_e2l(d);card=set_card(d,opponent='L2',card_id=read(d/'card.json')['card_id'].replace('_Q1_','_L2_'))
    c,p,size,sec=verify.verify_case(d,card,fixed)
    assert p['rules']['e2_applied']==a and card['block']=='H'
    out['e2l'].append(dict(case=m.name,opponent='L2 (H, the Q1 record relabelled)',records=p['records'],e2_applied=a))
    # (4) 拒否
    bmr_l2=SCRATCH/('l2_'+out['l2'][0]['case']);bmr_e2l=SCRATCH/('e2l_'+out['l2'][0]['case']);nn_l2=SCRATCH/('l2_'+out['l2'][2]['case'])
    card=read(nn_l2/'card.json');good=read(nn_l2/'opponent_binding.json')
    bad=dict(good,members_sha256=dict(good['members_sha256'],**{'model.pth':'0'*64}));(nn_l2/'opponent_binding.json').write_text(json.dumps(bad))
    out['rejections']['opponent bytes mismatch']=rejected(nn_l2,card,fixed);(nn_l2/'opponent_binding.json').write_text(json.dumps(good))
    assert verify.verify_case(nn_l2,card,fixed)  # 元に戻せば通る
    c=set_card(bmr_e2l,opponent='HS3');out['rejections']['BMR record labelled HS3']=rejected(bmr_e2l,c,fixed);set_card(bmr_e2l,opponent='BMR')
    c=set_card(bmr_l2,variant='E2L');out['rejections']['L2 record labelled E2L']=rejected(bmr_l2,c,fixed);set_card(bmr_l2,variant='L2')
    c=set_card(bmr_e2l,variant='L2');out['rejections']['E2L record labelled L2']=rejected(bmr_e2l,c,fixed);set_card(bmr_e2l,variant='E2L')
    assert verify.verify_case(bmr_e2l,read(bmr_e2l/'card.json'),fixed) and verify.verify_case(bmr_l2,read(bmr_l2/'card.json'),fixed)
    d=copy_case(nn_l2,'nn_as_bmr');(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='BMR',members_sha256=bmr_pins)))
    c=set_card(d,opponent='BMR');out['rejections']['NN opponent record labelled BMR']=rejected(d,c,fixed)
    s=SCRATCH/('e2l_'+out['l2'][0]['case'])
    # E2 の記録の改変（どれも、記録と出力の target はそろえる。E2 の再計算だけが見つけられる形）
    def keep_far(rs):
        r=next(r for r in rs if r['decision']['e1']['applied'])
        b=r['decision']['e1']['nn_target'];r['decision']['e1'].update(applied=False,applied_target=b,reason='escort within range');r['applied_action']['target']=b
    def hit_near(rs):
        r=next(r for r in rs if r['decision']['e1']['reason']=='escort within range')
        r['decision']['e1'].update(applied=True,applied_target=0,reason='hold fire on a distant escort track');r['applied_action']['target']=0
    def limit_40(rs):
        for r in rs:r['decision']['e1']['limit']=40000.0
    def output_differs(rs):
        r=next(r for r in rs if r['decision']['e1']['applied']);r['applied_action']['target']=r['decision']['e1']['nn_target']
    for name,fn in (('E2 record altered (escort beyond 30 km kept)',keep_far),('E2 applied to an escort within 30 km',hit_near),
                    ('limit recorded as 40 km (E1)',limit_40),('applied target differs from the e2 record',output_differs)):
        d=copy_case(bmr_l2,'e2l_tampered_'+fn.__name__);to_e2l(d,tamper=fn);(d/'s1_check.json').write_bytes((s/'s1_check.json').read_bytes())
        out['rejections'][name]=rejected(d,read(d/'card.json'),fixed)
    assert all(out['rejections'].values()),out['rejections']
    # 速攻型：相手のmemberの照合だけ（L2・E2Lの実記録が無い）
    for o in ('HS3','HK2'):
        pins=verify.opponent_pins(dict(opponent=o,block='G',variant='E2L'),fixed)
        assert pins==fixed['E2']['opponents'][o]['members_sha256']==read(ROOT/'experiments/2026-12-03_v2-screen/source_manifest.json')['V2']['opponents'][o]['members_sha256']
        out['hunter_pins'][o]=dict(members=len(pins),model_pth=pins.get('model.pth'))
    assert verify.opponent_pins(dict(opponent='L2',block='H',variant='E2L'),fixed)==l2_pins
    for bad in (dict(opponent='L2',block='G',variant='E2L'),dict(opponent='L2',block='H',variant='L2'),dict(opponent='Q1',block='H',variant='E2L')):
        try:verify.opponent_pins(bad,fixed);raise AssertionError(bad)
        except AssertionError as e:
            if e.args and e.args[0]==bad:raise
    out['status']='passed'
    out['note']=('V3・L2探索の実記録は外部traceが E1 以降の旗・E2の定数の名前を持たないため、写しの arm_flags にだけ値を足した（L2は None、E2Lは ESCORT_RANGE_HOLD=True・ESCORT_RANGE_M=30000.0）。'
                 'opponent_binding.json が無いため写しへ凍結した相手のmemberを書いた。E2Lの記録は実記録へ E2 をこの検査の中で当てはめたもの（Kaggleでの実動作は先頭jobで確かめる）。'
                 'H は L2探索の H（相手 Q1、同じR0系）の記録を相手 L2 として写したもの。')
    save(HERE/'check_test.json',out);print(json.dumps(dict(status='passed',l2=len(out['l2']),e2l=len(out['e2l']),rejections=len(out['rejections']),
        e2l_applied=[x['e2_applied'] for x in out['e2l']])))

if __name__=='__main__':main()
