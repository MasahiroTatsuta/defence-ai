"""LCD探索の verify_case（verify.py）を、Kaggleの実記録で確かめる（Hostのみ、新しい対戦0）。stdlibのみ。出力 check_test.json（local_checks.json が参照する）。
実記録は LCR 探索（experiments/2026-12-11_lcr-exploration、土台 LC・候補 LCR、Kaggle 上の全行再計算と Host 検査に合格済み）の G の試合（HS3・HK2・BMR・B26・A25）。
(1) LC：LCR 探索の LC の実記録のまま（外部traceの arm_flags に RAID_STRIKER_CLIMB_DELAY_S〈値 None〉を足すだけ）。相手のbytes・NN行動の再生・
    規則の全行再計算（lc_verify・evf_verify）が通り、hg・g2・hr の集計が無い。
(2) LCD：LCR 探索の LCR の実記録（Kaggle の native の HG・HR の行）へ、lcd-source の test_verify.apply_delay で上昇の遅れを当てはめた写し
    （HR(a) が当たった行のうち、引き金＋60秒より前の行は pitch を hr_hold の nn_pitch へ戻し、hr_hold を reason 'climb delay' の記録にする）。
    pitch を戻した行は deploy の出力（last_action_obs[1]）も戻した値へ書き直す。EVF の control の行は実記録のまま。カードを LCD、arm_flags に遅れの定数を足し、
    stream の証明と s1_check.json を Host の再計算で書き直す。verify_case が通り、遅れ・HR の集計が当てはめの数と一致する。
    軌跡は LCR の実記録のまま（遅れで突破役の高度が変わることはこの写しでは起きない。仕組みの確認の値は先頭jobの実記録で確かめる）。
    H ブロック（LCD 対 LC）の実記録は無いので G だけ（H の相手の組み立ては test_projection で確かめる）。
(3) 拒否：相手のbytesの食い違い、相手の取り違え、腕の取り違え（LC の記録を LCD、LCD の写しを LC、LCR の実記録をそのまま LCD として）、
    遅れの記録の改変（遅れの中で上がる・遅れの後の行を 'climb delay' にする・遅れの行の pitch を変える）、HG・HR の記録の改変（引き金の時刻・gate を反転・hr を消す）。
    規則の改変は Host の規則検査（s1_check）自身が拒み、改ざん前の s1_check.json の写しも verify_case が拒むことを確かめる。"""
import copy,hashlib,importlib.util,json,lzma,math,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import verify
from common import read,save
sys.path.insert(0,str(HERE/'helpers'))
from s1_check import verify as s1_check
def _load(source,name):
    """source dir の test_verify.py を別名で読む（その dir の common を使い、読んだ後に元へ戻す）。検査器は helpers と同じbytes（test_projection が照合）"""
    saved=sys.path[:];sys.path.insert(0,str(ROOT/'experiments'/source));c=sys.modules.pop('common')
    spec=importlib.util.spec_from_file_location(name,ROOT/'experiments'/source/'test_verify.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    sys.modules['common']=c;sys.path[:]=saved;return m


TD=_load('2026-12-13_lcd-source','lcd_source_test_verify')   # apply_delay（上昇の遅れの当てはめ）・rows_of だけを使う
LCRX=ROOT/'experiments/2026-12-11_lcr-exploration'
SCRATCH=Path('/private/tmp/claude-501/s/948434886420/scratchpad/lde_check_test')
NEW_FLAGS=('RAID_STRIKER_CLIMB_DELAY_S',)
LCD_FLAGS={'RAID_STRIKER_CLIMB_DELAY_S':60.0}


def lcrx_case(opponent,variant,k=0):
    plan=read(LCRX/'plan.json');n=0
    for job in plan['jobs']:
        root=Path(read(LCRX/'accepted'/(job['id']+'.json'))['output_root'])
        for card in job['cards']:
            if card['variant']==variant and card['block']=='G' and card['opponent']==opponent:
                if n==k:return root/'matches'/card['card_id']
                n+=1
    raise AssertionError((opponent,variant))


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


def to_lcd(d,tamper=None):
    """写し d（LCR の実記録）を LCD の記録へ（docstring (2)）。戻り値は (数, Hostの規則検査が拒んだ理由〈通れば None〉)。"""
    rows=TD.rows_of(d/'s1_legal.jsonl.xz');out,st=TD.apply_delay(rows);counts=dict(st)
    for o,r in zip(rows,out):
        if r['applied_action']['pitch']!=o['applied_action']['pitch']:
            r['last_action_obs'][1]=r['pitch_table'][r['applied_action']['pitch']];counts['pitch_rewritten']=counts.get('pitch_rewritten',0)+1
    if tamper:tamper(out,rows)
    write_stream(d,'s1_legal.jsonl.xz','stream',out)
    set_flags(d,LCD_FLAGS);set_card(d,variant='LCD')
    return counts,recheck(d)


def _restore(r,o):
    r['decision']['hr_hold']=copy.deepcopy(o['decision']['hr_hold']);r['applied_action']['pitch']=o['applied_action']['pitch'];r['last_action_obs'][1]=o['last_action_obs'][1]


def t_climb_in_delay(out,rows):
    i=next(i for i,(r,o) in enumerate(zip(out,rows)) if r['decision']['hr_hold']['reason']=='climb delay' and o['applied_action']['pitch']!=r['applied_action']['pitch']);_restore(out[i],rows[i])


def t_delay_after(out,rows):
    r=next(r for r in out if r['decision']['hr_hold']['applied']);h=r['decision']['hr_hold'];pre=h['nn_pitch']
    r['decision']['hr_hold']=dict(applied=False,nn_pitch=pre,applied_pitch=pre,altitude=h['altitude'],command_deg=None,reason='climb delay')
    r['applied_action']['pitch']=pre;r['last_action_obs'][1]=r['pitch_table'][pre]


def t_delay_pitch(out,rows):
    r=next(r for r in out if r['decision']['hr_hold']['reason']=='climb delay');h=r['decision']['hr_hold'];p=(h['applied_pitch']+1)%len(r['pitch_table'])
    h['applied_pitch']=p;r['applied_action']['pitch']=p;r['last_action_obs'][1]=r['pitch_table'][p]


def t_trigger(out,rows):
    r=next(r for r in out if r['decision']['hg']['active']);r['decision']['hg']['trigger_time']+=1.


def t_gate_flip(out,rows):
    r=next(r for r in out if r['decision']['hr']['gated'] and not r['decision']['hr_hold']['applied'] and r['decision']['hr_hold']['reason']!='climb delay');r['decision']['hr']['gated']=False


def t_hr_missing(out,rows):next(r for r in out if r['decision']['hr']['gated'])['decision'].pop('hr')


TAMPER={'climb inside the delay':t_climb_in_delay,'climb delay after 60 s':t_delay_after,'pitch changed in the delay':t_delay_pitch,
        'hg trigger time':t_trigger,'hr gate flipped':t_gate_flip,'hr record removed':t_hr_missing}


def main():
    fixed=read(HERE/'source_manifest.json')
    out=dict(lc=[],lcd=[],rejections={},rule_check_rejections={},hunter_pins={})
    if SCRATCH.exists():shutil.rmtree(SCRATCH)
    SCRATCH.mkdir(parents=True)
    for o in ('BMR','B26','A25','HS3','HK2'):
        m=lcrx_case(o,'LC')
        d=copy_case(m,'lc_'+m.name);set_flags(d,{});card=read(d/'card.json')
        c,p,size,sec=verify.verify_case(d,card,fixed)
        assert not any(k.startswith(('hg_','g2_','hr_')) for k in p['rules']) and p['rules']['evf_rows']>0
        out['lc'].append(dict(case=m.name,opponent=o,records=p['records'],bytes=size))
        m=lcrx_case(o,'LCR',k=(0 if o in ('BMR','A25') else 1))
        d=copy_case(m,'lcd_'+m.name);counts,err=to_lcd(d);assert err is None,(m.name,err)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed);r=p['rules']
        assert r['hg_records']==p['records'] and r['hr_records']==p['records'],(m.name,counts)
        assert (r['hr_hold_delayed'],r['hr_hold_applied'],r['hr_hold_changed'])==(counts.get('delayed',0),counts.get('hold',0),counts.get('hold_changed',0)),(m.name,counts,r)
        assert len(r['hr_hold_altitudes_after_trigger_240'])==counts.get('hold_after_240',0),(m.name,counts)
        out['lcd'].append(dict(case=m.name,opponent=o,records=p['records'],bytes=size,hg_triggered=r['hg_triggered'],g2_applied=r['g2_applied'],
                               hg_l1_early_applied=r['hg_l1_early_applied'],pd_applied=r['pd_applied'],hr_gated_rows=r['hr_gated_rows'],
                               hr_hold_applied=r['hr_hold_applied'],hr_hold_delayed=r['hr_hold_delayed'],hr_hold_changed=r['hr_hold_changed'],
                               hr_high_limit_rows=r['hr_high_limit_rows'],counts=counts))
    assert sum(x['g2_applied'] for x in out['lcd'])>0 and sum(x['hg_l1_early_applied'] for x in out['lcd'])>0
    assert sum(x['hr_hold_changed'] for x in out['lcd'])>0 and sum(x['hr_high_limit_rows'] for x in out['lcd'])>0 and sum(x['hr_hold_delayed'] for x in out['lcd'])>0
    R=out['rejections'];hs=SCRATCH/('lcd_'+out['lcd'][3]['case']);lcb=SCRATCH/('lc_'+out['lc'][0]['case'])
    d=copy_case(hs,'x_opp_bytes');b=read(d/'opponent_binding.json');n=sorted(b['members_sha256'])[0];b['members_sha256'][n]='0'*64
    (d/'opponent_binding.json').write_text(json.dumps(b));R['opponent bytes changed']=rejected(d,read(d/'card.json'),fixed)
    d=copy_case(hs,'x_opp_swap');R['HS3 record as HK2']=rejected(d,set_card(d,opponent='HK2'),fixed)
    d=copy_case(lcb,'x_lc_as_lcd');R['LC record as LCD']=rejected(d,set_card(d,variant='LCD'),fixed)
    d=copy_case(hs,'x_lcd_as_lc');R['LCD record as LC']=rejected(d,set_card(d,variant='LC'),fixed)
    src=lcrx_case('HS3','LCR',k=1)
    d=copy_case(src,'x_lcr_as_lcd');set_flags(d,LCD_FLAGS);set_card(d,variant='LCD');err=recheck(d)
    assert err is not None,'s1_check accepted unmodified LCR rows as LCD';out['rule_check_rejections']['LCR rows without the delay']=err
    good=copy_case(src,'x_good');_,err=to_lcd(good);assert err is None,err
    shutil.copyfile(good/'s1_check.json',d/'s1_check.json');R['LCR rows without the delay (old s1_check.json)']=rejected(d,read(d/'card.json'),fixed)
    for label,t in TAMPER.items():
        d=copy_case(src,'x_'+label.replace(' ','_'));_,err=to_lcd(d,t)
        assert err is not None,('s1_check accepted a tampered copy',label)
        out['rule_check_rejections'][label]=err
        shutil.copyfile(good/'s1_check.json',d/'s1_check.json')
        R[label+' (old s1_check.json)']=rejected(d,read(d/'card.json'),fixed)
    assert all(R.values()),{k:v for k,v in R.items() if not v}
    for o in ('HS3','HK2','BMR','B26','A25'):
        out['hunter_pins'][o]=verify.opponent_pins(dict(opponent=o,block='G',variant='LCD'),fixed)==verify.opponent_pins(dict(opponent=o,block='G',variant='LC'),fixed)
    assert all(out['hunter_pins'].values())
    out['status']='passed';out['source_cases']=str(LCRX.relative_to(ROOT))
    save(HERE/'check_test.json',out)
    print(json.dumps(dict(status='passed',lc=len(out['lc']),lcd=len(out['lcd']),rejections=len(R),
        lcd_counts=[(x['opponent'],x['hg_triggered'],x['g2_applied'],x['hr_gated_rows'],x['hr_hold_applied'],x['hr_hold_delayed'],x['hr_hold_changed'],x['hr_high_limit_rows']) for x in out['lcd']]),ensure_ascii=False))


if __name__=='__main__':main()
