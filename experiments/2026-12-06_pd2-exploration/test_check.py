"""PD探索の verify_case（verify.py）を、Kaggleの実記録で確かめる（Hostのみ、新しい対戦0）。stdlibのみ。出力 check_test.json（local_checks.json が参照する）。
E2探索の test_check と同じ組み立てで、当てはめる規則を E2 から PD に替えたもの。
(1) L2×BMR：V3の実記録（L2 × BMR、2試合）。V3は opponent_binding.json を残していないので、写しへ凍結したBMRのmemberを書く。
    V3の外部trace（s1_probe）は E1 以降の旗・PDの定数の名前を持たないので、写しの s1_probe_manifest.json の arm_flags にだけその名前を値 None で足す（L2の値と同じ）。
    相手の設定（配布BenchMarkの Random）・NNの数（1）・規則の全行再計算（l2_verify）が通り、PDの集計が無い。
(2) L2×B26・A25（NNの相手）：L2探索（11/27）の実記録（各1試合）。opponent_binding.json を写しへ書き、arm_flags に E1 以降の名前（値 None）を足す。
    相手のbytes・相手の設定・NNの数（2）・NN行動の再生・規則の全行再計算が通る。
(3) PDL：上の(1)(2)の写しに、PDをこの検査の中で当てはめた記録（s1_legal の pd の記録と applied_action の turn）を作り、
    カードを PDL、arm_flags の POST_LAUNCH_DRAG を True、s1_probe_manifest の stream の証明を書き直し、s1_check.json を Host の再計算で書き直したもの。
    verify_case が通り、PDが当たった行が0より多い。当てはめは pd2-source の test_verify.apply_pd（自機の弾は同じ行の NN の入力 friend_missile から、
    撃った機体は発射時刻と最初に見えた位置で決める。PDの判断は pd_reference.decide、turn は記録した基底で機体の水平座標へ移した turn 表の最も近い値）。
    PDが turn を変えた行は、deploy の出力（last_action_obs[0] と dstDir の水平の向き）も、適用した turn の値へ書き直す
    （Hostの検査は deploy が実際に向けた方位を適用した turn と照合するため。Kaggleで PD の turn が deploy の出力へ届くことは pd2-source の test_agent・test_l2_base で確かめた）。
    H：L2探索の H の記録（相手 Q1）を、相手を L2 とした写し（opponent_binding.json は L2 の凍結member）へ PD を当てはめたもの。
(4) 拒否：相手のbytesの食い違い、相手の取り違え（BMRの記録を HS3 として）、腕の取り違え（L2の記録を PDL、PDLの記録を L2 として）、
    BMRの設定の食い違い（NNの相手の記録を BMR として）、PDの記録の改変（当たった行を当たらなかったことにして turn と出力も戻す、15秒を越えた弾で当てる、
    NNの入力に無い弾〈推定目標の位置を1kmずらす。PDの再計算は記録どおりなので NN との照合だけが見つける〉、発射済みの数の食い違い、
    PDの無い行で turn を変える〈出力もそろえる〉）。
速攻型（HS3・HK2）のL2・PDLの実記録は無いので、相手のmemberの照合（opponent_pins）だけを単体で確かめる（E2探索の test_check と同じ照合の式）。"""
import copy,hashlib,importlib.util,json,lzma,math,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import verify
from common import read,save,sha
sys.path.insert(0,str(HERE/'helpers'))
from s1_check import verify as s1_check
_spec=importlib.util.spec_from_file_location('pd_source_test_verify',ROOT/'experiments/2026-12-06_pd2-source/test_verify.py')
PV=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(PV)   # apply_pd（PDの当てはめ）だけを使う。pd_reference・pd_verify は helpers と同じbytes（test_projection が照合）
SCRATCH=Path('/private/tmp/claude-501/s/948434886420/scratchpad/pd2e_check_test')
NEW_FLAGS=('ESCORT_RANGE_HOLD','STRIKER_CLOSING_DISCIPLINE','ESCORT_RANGE_BY_ALTITUDE','STRIKER_HOLD_ALTITUDE_M','GUARD_HOLD_ALTITUDE_M','STRIKER_THREAT_DESCENT',
           'EVASION_TOWARD_NOSE','ESCORT_RANGE_M','EVASION_FAST','POST_LAUNCH_DRAG')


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


def set_flags(d,pd_on):
    m=read(d/'s1_probe_manifest.json')
    for v in m['modules'].values():
        for k in NEW_FLAGS:
            if k not in v['arm_flags']:v['arm_flags'][k]=None
        v['arm_flags']['POST_LAUNCH_DRAG']=True if pd_on else None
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


def rewrite_output(r,turn):
    """deploy の出力（last_action_obs[0]・dstDir の水平の向き）を、自機MWSの無い行の turn の値へそろえる（s1_check の expected_az と同じ式）"""
    delta=r['turn_table'][turn];direction=[math.cos(delta)*a+math.sin(delta)*b for a,b in zip(*r['body_basis'])]
    az=math.atan2(direction[1],direction[0]);r['last_action_obs'][0]=az
    h=math.hypot(r['dstDir'][0],r['dstDir'][1]);r['dstDir']=[h*math.cos(az),h*math.sin(az),r['dstDir'][2]]


def write_rows(d,rows):
    data=b''.join((json.dumps(r,allow_nan=False)+'\n').encode() for r in rows)
    with lzma.open(d/'s1_legal.jsonl.xz','wb') as f:f.write(data)
    m=read(d/'s1_probe_manifest.json')
    m['stream']=dict(m['stream'],uncompressed_bytes=len(data),uncompressed_sha256=hashlib.sha256(data).hexdigest(),compressed_bytes=(d/'s1_legal.jsonl.xz').stat().st_size)
    (d/'s1_probe_manifest.json').write_text(json.dumps(m))


def to_pdl(d,tamper=None):
    """写し d の s1_legal を PDL の記録へ（docstring (3)）。戻り値は (PDが当たった行の数, turn が変わった行の数, Hostの規則検査 s1_check が拒んだ理由〈通れば None〉)。"""
    rows,_,applied=PV.apply_pd(d);changed=0
    for r in rows:
        p=r['decision']['pd']
        if p['applied'] and p['applied_turn']!=p['nn_turn']:rewrite_output(r,p['applied_turn']);changed+=1
    if tamper:tamper(rows)
    write_rows(d,rows)
    set_flags(d,True);set_card(d,variant='PDL')
    try:p=s1_check(d);err=None
    except AssertionError as e:p=None;err=('AssertionError: %s'%(e,))[:300]
    if p is not None:(d/'s1_check.json').write_text(json.dumps(p))
    return applied,changed,err


def main():
    fixed=read(HERE/'source_manifest.json');bmr_pins=read(HERE/'pd_opponents.json')['members_sha256']['BMR'];slow=fixed['PD']['base']['spec']['bindings']['opponents']
    l2_pins=fixed['PD']['arms']['L2']['members_sha256']
    out=dict(l2=[],pdl=[],rejections={},rule_check_rejections={},hunter_pins={})
    if SCRATCH.exists():shutil.rmtree(SCRATCH)
    SCRATCH.mkdir(parents=True)
    # (1) L2×BMR：V3
    for m in find('experiments/2026-12-05_v3-screen',lambda c:c['variant']=='L2' and c['opponent']=='BMR',2):
        d=copy_case(m,'l2_'+m.name);(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='BMR',members_sha256=bmr_pins)));set_flags(d,False)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
        assert not any(k.startswith('pd_') for k in p['rules'])
        out['l2'].append(dict(case=m.name,opponent='BMR',records=p['records'],bytes=size))
    # (2) L2×B26・A25：L2探索
    for o in ('B26','A25'):
        m,=find('experiments/2026-11-27_l2-exploration',lambda c,o=o:c['variant']=='L2' and c['opponent']==o and c['block']=='G',1)
        d=copy_case(m,'l2_'+m.name);(d/'opponent_binding.json').write_text(json.dumps(dict(opponent=o,members_sha256=slow[o]['members_sha256'])));set_flags(d,False)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
        out['l2'].append(dict(case=m.name,opponent=o,records=p['records'],bytes=size))
    # (3) PDL：(1)(2) の写しへ PD を当てはめる。H は L2探索の H（相手 Q1）を相手 L2 として
    for x in list(out['l2']):
        d=copy_case(SCRATCH/('l2_'+x['case']),'pdl_'+x['case']);a,ch,err=to_pdl(d);assert err is None,(x['case'],err)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
        r=p['rules'];assert r['pd_applied']==a>0 and r['pd_changed']==ch and r['pd_records']==r['pd_nn_rows']==p['records'] and r['pd_invalid']==0,(x['case'],r)
        out['pdl'].append(dict(case=x['case'],opponent=x['opponent'],records=p['records'],pd_applied=a,pd_changed=ch,pd_nn_matched=r['pd_nn_matched'],
                               pd_recent_rows=r['pd_recent_rows'],actual_turn_changes=p['actual_turn_changes']))
    # H の記録は、並び順で最初の「支援機が撃っていて PD が当たる」試合を使う（支援機が一度も撃たない試合では PD の検査にならない）。飛ばした試合の数を記録する
    skipped_h=[]
    for m in find('experiments/2026-11-27_l2-exploration',lambda c:c['variant']=='L2' and c['block']=='H',8):
        d=copy_case(m,'pdl_H_'+m.name);(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='L2',members_sha256=l2_pins)));set_flags(d,False)
        a,ch,err=to_pdl(d);assert err is None,err
        if a>0:break
        skipped_h.append(m.name);shutil.rmtree(d)
    else:raise AssertionError('no H record with PD rows in the first 8')
    out['h_records_skipped_without_pd_rows']=skipped_h
    card=set_card(d,opponent='L2',card_id=read(d/'card.json')['card_id'].replace('_Q1_','_L2_'))
    c,p,size,sec=verify.verify_case(d,card,fixed)
    assert p['rules']['pd_applied']==a>0 and p['rules']['pd_changed']==ch and card['block']=='H'
    out['pdl'].append(dict(case=m.name,opponent='L2 (H, the Q1 record relabelled)',records=p['records'],pd_applied=a,pd_changed=ch,pd_nn_matched=p['rules']['pd_nn_matched']))
    # (4) 拒否
    bmr_l2=SCRATCH/('l2_'+out['l2'][0]['case']);bmr_pdl=SCRATCH/('pdl_'+out['l2'][0]['case']);nn_l2=SCRATCH/('l2_'+out['l2'][2]['case'])
    card=read(nn_l2/'card.json');good=read(nn_l2/'opponent_binding.json')
    bad=dict(good,members_sha256=dict(good['members_sha256'],**{'model.pth':'0'*64}));(nn_l2/'opponent_binding.json').write_text(json.dumps(bad))
    out['rejections']['opponent bytes mismatch']=rejected(nn_l2,card,fixed);(nn_l2/'opponent_binding.json').write_text(json.dumps(good))
    assert verify.verify_case(nn_l2,card,fixed)  # 元に戻せば通る
    c=set_card(bmr_pdl,opponent='HS3');out['rejections']['BMR record labelled HS3']=rejected(bmr_pdl,c,fixed);set_card(bmr_pdl,opponent='BMR')
    c=set_card(bmr_l2,variant='PDL');out['rejections']['L2 record labelled PDL']=rejected(bmr_l2,c,fixed);set_card(bmr_l2,variant='L2')
    c=set_card(bmr_pdl,variant='L2');out['rejections']['PDL record labelled L2']=rejected(bmr_pdl,c,fixed);set_card(bmr_pdl,variant='PDL')
    assert verify.verify_case(bmr_pdl,read(bmr_pdl/'card.json'),fixed) and verify.verify_case(bmr_l2,read(bmr_l2/'card.json'),fixed)
    d=copy_case(nn_l2,'nn_as_bmr');(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='BMR',members_sha256=bmr_pins)))
    c=set_card(d,opponent='BMR');out['rejections']['NN opponent record labelled BMR']=rejected(d,c,fixed)
    s=SCRATCH/('pdl_'+out['l2'][0]['case'])
    # PD の記録の改変（どれも、記録と deploy の出力はそろえる。PD の再計算・NN との照合・土台の検査だけが見つけられる形）
    ap=lambda r:r['decision']['pd']['applied']
    def undo(rs):
        r=next(r for r in rs if ap(r) and r['decision']['pd']['applied_turn']!=r['decision']['pd']['nn_turn'])
        p=r['decision']['pd'];b=p['nn_turn'];p.update(applied=False,applied_turn=b,bearing=None,reason='no recent own launch');p.pop('body_relative_bearing')
        r['applied_action']['turn']=b;r['decision']['applied_turn']=b;rewrite_output(r,b)
    def outside(rs):
        r=next(r for r in rs if ap(r) and len(r['decision']['pd']['missiles'])==1);p=r['decision']['pd']
        p['missiles'][0][0]=15.5;p['flight_time']=15.5
    def not_in_nn(rs):
        # 推定目標を1kmずらし、その行の PD の判断・機体基準の方位・turn・deploy の出力をずらした値で作り直す（PDの再計算と出力の照合は通り、NN との照合だけが見つける）
        r=next(r for r in rs if ap(r) and len(r['decision']['pd']['missiles'])==1);p=r['decision']['pd'];d=r['decision'];inp=r['input']
        p['missiles'][0][1][0]+=1000.
        own=next(f for f in inp['friends'] if f['name']==inp['own'])
        got=PV.pd.decide(inp['own'],tuple(own['p']),[(m[0],tuple(m[1])) for m in p['missiles']],d.get('strikers'),PV.pd_verify.turn_changed(d),inp.get('own_mws'))
        assert got['applied'];p.update(got)
        b=got['bearing'];wanted=[math.cos(b)*x+math.sin(b)*y for x,y in zip(*r['team_basis'])]
        rel=math.atan2(sum(x*y for x,y in zip(wanted,r['body_basis'][1])),sum(x*y for x,y in zip(wanted,r['body_basis'][0])))
        sel=PV.nearest(r['turn_table'],rel,p['nn_turn']);p.update(body_relative_bearing=rel,applied_turn=sel)
        r['applied_action']['turn']=sel;d['applied_turn']=sel;rewrite_output(r,sel)
    def launched(rs):
        r=next(r for r in rs if r['decision']['pd']['launched']>0);r['decision']['pd']['total']+=1
    def silent_turn(rs):
        r=next(r for r in rs if not ap(r) and r['decision']['pd']['reason']=='no recent own launch' and not r['input']['own_mws'] and not r['decision'].get('intervenes')
               and not r['decision'].get('p1',{}).get('applied') and not r['decision'].get('l1',{}).get('applied'))
        t=(r['applied_action']['turn']+1)%len(r['turn_table']);r['applied_action']['turn']=t;r['decision']['applied_turn']=t;r['decision']['pd']['applied_turn']=t;rewrite_output(r,t)
    for name,fn in (('PD record undone (turn and deploy output restored)',undo),('PD applied with a missile older than 15 s',outside),
                    ('own missile not in the NN friend_missile input (target shifted 1 km)',not_in_nn),('launched differs from carried minus remaining',launched),
                    ('turn changed on a row without PD (deploy output aligned)',silent_turn)):
        # Hostの規則検査（s1_check）自身が拒むこと（Kaggleの s1_check.json との食い違いだけで落ちたのでないこと）を確かめ、
        # そのうえで Kaggle側の s1_check.json を改ざん前のものにした写しを verify_case が拒むことも確かめる
        d=copy_case(bmr_l2,'pdl_tampered_'+fn.__name__);_,_,err=to_pdl(d,tamper=fn);assert err,(name,'s1_check accepted the tampered record')
        out['rule_check_rejections'][name]=err
        (d/'s1_check.json').write_bytes((s/'s1_check.json').read_bytes())
        out['rejections'][name]=rejected(d,read(d/'card.json'),fixed)
    assert all(out['rejections'].values()),out['rejections']
    # 速攻型：相手のmemberの照合だけ（L2・PDLの実記録が無い）
    for o in ('HS3','HK2'):
        pins=verify.opponent_pins(dict(opponent=o,block='G',variant='PDL'),fixed)
        assert pins==fixed['PD']['opponents'][o]['members_sha256']==read(ROOT/'experiments/2026-12-03_v2-screen/source_manifest.json')['V2']['opponents'][o]['members_sha256']
        out['hunter_pins'][o]=dict(members=len(pins),model_pth=pins.get('model.pth'))
    assert verify.opponent_pins(dict(opponent='L2',block='H',variant='PDL'),fixed)==l2_pins
    for bad in (dict(opponent='L2',block='G',variant='PDL'),dict(opponent='L2',block='H',variant='L2'),dict(opponent='Q1',block='H',variant='PDL')):
        try:verify.opponent_pins(bad,fixed);raise AssertionError(bad)
        except AssertionError as e:
            if e.args and e.args[0]==bad:raise
    out['status']='passed'
    out['note']=('V3・L2探索の実記録は外部traceが E1 以降の旗・PDの定数の名前を持たないため、写しの arm_flags にだけ値を足した（L2は None、PDLは POST_LAUNCH_DRAG=True）。'
                 'opponent_binding.json が無いため写しへ凍結した相手のmemberを書いた。PDLの記録は実記録へ PD をこの検査の中で当てはめたもの（Kaggleでの実動作は先頭jobで確かめる）。'
                 'PDが turn を変えた行は deploy の出力も適用した turn へ書き直した（Hostの検査が照合するため）。H は L2探索の H（相手 Q1、同じR0系）の記録を相手 L2 として写したもの（並び順で最初の、支援機が撃っていて PD が当たる試合。飛ばした試合は h_records_skipped_without_pd_rows）。')
    out['files_sha256']={n:sha(ROOT/'experiments/2026-12-06_pd2-source'/n) for n in ('test_verify.py','verify/pd_verify.py','verify/pd_reference.py')}
    save(HERE/'check_test.json',out);print(json.dumps(dict(status='passed',l2=len(out['l2']),pdl=len(out['pdl']),rejections=len(out['rejections']),
        pdl_applied=[x['pd_applied'] for x in out['pdl']],pdl_changed=[x['pd_changed'] for x in out['pdl']])))

if __name__=='__main__':main()
