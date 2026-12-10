"""LCH探索の verify_case（verify.py）を、Kaggleの実記録で確かめる（Hostのみ、新しい対戦0）。stdlibのみ。出力 check_test.json（local_checks.json が参照する）。
実記録は LC 独立追試（experiments/2026-12-09_lc-confirmation、土台 L2・候補 LC）の LC の G の試合（HS3・HK2・BMR・B26・A25）。
(1) LC：実記録のまま（外部traceの arm_flags に RAID_GUARD〈値 None〉を足すだけ）。相手のbytes・NN行動の再生・規則の全行再計算（lc_verify・evf_verify）が通り、hg・g2 の集計が無い。
(2) LCH：同じ実記録へ、lch-source の test_verify.apply_hg で HG を当てはめた写し（引き金・630秒より前の L1・守り役の高度保持・PD の再計算）。
    turn を変えた行は deploy の出力（last_action_obs[0] と dstDir の水平の向き）を、pitch を変えた行は last_action_obs[1] を、適用した値へ書き直す。
    EVF の control の行は実記録のまま。カードを LCH、arm_flags に RAID_GUARD=True を足し、stream の証明と s1_check.json を Host の再計算で書き直す。verify_case が通る。
    H ブロック（LCH 対 LC）の実記録は無いので G だけ（H の相手の組み立ては test_projection で確かめる）。
(3) 拒否：相手のbytesの食い違い、相手の取り違え、腕の取り違え（LC の記録を LCH、LCH の記録を LC として）、HG の記録の改変（引き金の時刻・g2 の pitch・hg を消す）。
    規則の改変は Host の規則検査（s1_check）自身が拒み、改ざん前の s1_check.json の写しも verify_case が拒むことを確かめる。"""
import hashlib,importlib.util,json,lzma,math,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import verify
from common import read,save
sys.path.insert(0,str(HERE/'helpers'))
from s1_check import verify as s1_check
_saved=sys.path[:];sys.path.insert(0,str(ROOT/'experiments/2026-12-10_lch-source'));_c=sys.modules.pop('common')
_spec=importlib.util.spec_from_file_location('lch_source_test_verify',ROOT/'experiments/2026-12-10_lch-source/test_verify.py')
TV=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(TV)   # apply_hg（HG の当てはめ）だけを使う。検査器は helpers と同じbytes（test_projection が照合）
sys.modules['common']=_c;sys.path[:]=_saved
LCC=ROOT/'experiments/2026-12-09_lc-confirmation'
SCRATCH=Path('/private/tmp/claude-501/s/948434886420/scratchpad/lhe_check_test')
NEW_FLAGS=('RAID_GUARD',)


def lcc_case(opponent,k=0):
    plan=read(LCC/'plan.json');n=0
    for job in plan['jobs']:
        root=Path(read(LCC/'accepted'/(job['id']+'.json'))['output_root'])
        for card in job['cards']:
            if card['variant']=='LC' and card['block']=='G' and card['opponent']==opponent:
                if n==k:return root/'matches'/card['card_id']
                n+=1
    raise AssertionError(opponent)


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


def to_lch(d,lch_flags,tamper=None):
    """写し d（LC の実記録）を LCH の記録へ（docstring (2)）。戻り値は (数, Hostの規則検査が拒んだ理由〈通れば None〉)。"""
    rows=TV.rows_of(d/'s1_legal.jsonl.xz');out,st,trig=TV.apply_hg(rows);counts=dict(st,triggered=trig)
    for o,r in zip(rows,out):
        if r['applied_action']['turn']!=o['applied_action']['turn']:
            assert not r['input']['own_mws'];rewrite_output(r,r['applied_action']['turn']);counts['turn_rewritten']=counts.get('turn_rewritten',0)+1
        if r['applied_action']['pitch']!=o['applied_action']['pitch']:
            r['last_action_obs'][1]=r['pitch_table'][r['applied_action']['pitch']];counts['pitch_rewritten']=counts.get('pitch_rewritten',0)+1
    if tamper:tamper(out)
    write_stream(d,'s1_legal.jsonl.xz','stream',out)
    set_flags(d,lch_flags);set_card(d,variant='LCH')
    return counts,recheck(d)


def t_trigger(rows):
    r=next(r for r in rows if r['decision']['hg']['active']);r['decision']['hg']['trigger_time']+=1.


def t_pitch(rows):
    r=next(r for r in rows if r['decision'].get('g2',{}).get('applied'));g=r['decision']['g2'];g['applied_pitch']=(g['applied_pitch']+1)%len(r['pitch_table']);r['applied_action']['pitch']=g['applied_pitch']
    r['last_action_obs'][1]=r['pitch_table'][g['applied_pitch']]


def t_hg_missing(rows):next(r for r in rows if r['decision']['hg']['active'])['decision'].pop('hg')


TAMPER={'hg trigger time':t_trigger,'g2 pitch':t_pitch,'hg record removed':t_hg_missing}


def main():
    fixed=read(HERE/'source_manifest.json');lch_flags={'RAID_GUARD':True}
    out=dict(lc=[],lch=[],rejections={},rule_check_rejections={},hunter_pins={})
    if SCRATCH.exists():shutil.rmtree(SCRATCH)
    SCRATCH.mkdir(parents=True)
    for o in ('BMR','B26','A25','HS3','HK2'):
        m=lcc_case(o)
        d=copy_case(m,'lc_'+m.name);set_flags(d,{});card=read(d/'card.json')
        c,p,size,sec=verify.verify_case(d,card,fixed)
        assert not any(k.startswith(('hg_','g2_')) for k in p['rules']) and p['rules']['evf_rows']>0
        out['lc'].append(dict(case=m.name,opponent=o,records=p['records'],bytes=size))
        d=copy_case(m,'lch_'+m.name);counts,err=to_lch(d,lch_flags);assert err is None,(m.name,err)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed);r=p['rules']
        assert r['hg_records']==p['records'] and r['g2_applied']==counts.get('hold_rows',0) and r['hg_triggered']==counts['triggered'],(m.name,counts)
        out['lch'].append(dict(case=m.name,opponent=o,records=p['records'],bytes=size,hg_triggered=r['hg_triggered'],g2_applied=r['g2_applied'],
                               hg_l1_early_applied=r['hg_l1_early_applied'],pd_applied=r['pd_applied'],counts=counts))
    assert sum(x['g2_applied'] for x in out['lch'])>0 and sum(x['hg_l1_early_applied'] for x in out['lch'])>0
    R=out['rejections'];hs=SCRATCH/('lch_'+out['lch'][3]['case']);lcb=SCRATCH/('lc_'+out['lc'][0]['case'])
    d=copy_case(hs,'x_opp_bytes');b=read(d/'opponent_binding.json');n=sorted(b['members_sha256'])[0];b['members_sha256'][n]='0'*64
    (d/'opponent_binding.json').write_text(json.dumps(b));R['opponent bytes changed']=rejected(d,read(d/'card.json'),fixed)
    d=copy_case(hs,'x_opp_swap');R['HS3 record as HK2']=rejected(d,set_card(d,opponent='HK2'),fixed)
    d=copy_case(lcb,'x_lc_as_lch');R['LC record as LCH']=rejected(d,set_card(d,variant='LCH'),fixed)
    d=copy_case(hs,'x_lch_as_lc');R['LCH record as LC']=rejected(d,set_card(d,variant='LC'),fixed)
    src=lcc_case('HS3');good=copy_case(src,'x_good');_,err=to_lch(good,lch_flags);assert err is None,err
    for label,t in TAMPER.items():
        d=copy_case(src,'x_'+label.replace(' ','_'));_,err=to_lch(d,lch_flags,t)
        assert err is not None,('s1_check accepted a tampered copy',label)
        out['rule_check_rejections'][label]=err
        shutil.copyfile(good/'s1_check.json',d/'s1_check.json')
        R[label+' (old s1_check.json)']=rejected(d,read(d/'card.json'),fixed)
    assert all(R.values()),{k:v for k,v in R.items() if not v}
    for o in ('HS3','HK2','BMR','B26','A25'):
        out['hunter_pins'][o]=verify.opponent_pins(dict(opponent=o,block='G',variant='LCH'),fixed)==verify.opponent_pins(dict(opponent=o,block='G',variant='LC'),fixed)
    assert all(out['hunter_pins'].values())
    out['status']='passed';out['source_cases']=str(LCC.relative_to(ROOT))
    save(HERE/'check_test.json',out)
    print(json.dumps(dict(status='passed',lc=len(out['lc']),lch=len(out['lch']),rejections=len(R),
        lch_counts=[(x['opponent'],x['hg_triggered'],x['g2_applied'],x['hg_l1_early_applied']) for x in out['lch']]),ensure_ascii=False))


if __name__=='__main__':main()
