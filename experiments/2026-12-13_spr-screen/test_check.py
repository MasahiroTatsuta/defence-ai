"""SPR の試験の verify_case（verify.py）を、Kaggleの実記録で確かめる（Hostのみ、新しい対戦0）。stdlibのみ。出力 check_test.json（local_checks.json が参照する）。
実記録は LCD 探索（experiments/2026-12-13_lcd-exploration、土台 LC・候補 LCD、Kaggle 上の全行再計算と Host 検査に合格済み）の G の試合（HS3・HK2・BMR・B26・A25）。
(1) LC：LCD 探索の LC の実記録のまま（外部traceの arm_flags に SPRINT〈値 None〉を足すだけ）。相手のbytes・NN行動の再生・
    規則の全行再計算（lc_verify・evf_verify）が通り、hg・g2・hr・spr の集計が無い。
(2) SPR：LCD 探索の LCD の実記録（Kaggle の native の行）へ、spr-source の test_verify.apply_spr で本物の adapter の SPR の段を当てはめた写し
    （SPR の行は turn・pitch を変え、deploy の出力 last_action_obs・dstDir も書き直す。EVF の control の行は実記録のまま）。カードを SPR、arm_flags に SPRINT を足し、
    stream の証明と s1_check.json を Host の再計算で書き直す。verify_case が通り、SPR の集計が当てはめの数と一致する。
    軌跡は LCD の実記録のまま（SPR で突破役の高度・位置が変わることはこの写しでは起きない。仕組みの確認の値は先頭jobの実記録で確かめる）。
    H ブロック（SPR 対 LC）の実記録は無いので G だけ（H の相手の組み立ては test_projection で確かめる）。
(3) 拒否：相手のbytesの食い違い、相手の取り違え、腕の取り違え（LC の記録を SPR、SPR の写しを LC、LCD の実記録をそのまま SPR として）、
    SPR の記録の改変（spr-source の test_verify の改ざん6種：働く行の turn・pitch をずらす・回避の角度の符号・phase を消す・spr を消す・行動へ当てない）。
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


TS=_load('2026-12-13_spr-source','spr_source_test_verify')   # apply_spr（本物の adapter の SPR の段の当てはめ）・rows_of・改ざん6種だけを使う
LCDX=ROOT/'experiments/2026-12-13_lcd-exploration'
SCRATCH=Path('/private/tmp/claude-501/s/948434886420/scratchpad/spr_check_test')
NEW_FLAGS=('SPRINT',)
SPR_FLAGS={'SPRINT':True}


def lcdx_case(opponent,variant,k=0):
    plan=read(LCDX/'plan.json');n=0
    for job in plan['jobs']:
        root=Path(read(LCDX/'accepted'/(job['id']+'.json'))['output_root'])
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


def to_spr(d,tamper=None):
    """写し d（LCD の実記録）を SPR の記録へ（docstring (2)）。戻り値は (数, Hostの規則検査が拒んだ理由〈通れば None〉)。"""
    rows=TS.rows_of(d/'s1_legal.jsonl.xz');out,counts=TS.apply_spr(rows)
    if tamper:tamper(out)
    write_stream(d,'s1_legal.jsonl.xz','stream',out)
    set_flags(d,SPR_FLAGS);set_card(d,variant='SPR')
    return dict(counts),recheck(d)


def main():
    fixed=read(HERE/'source_manifest.json')
    out=dict(lc=[],spr=[],rejections={},rule_check_rejections={},hunter_pins={})
    if SCRATCH.exists():shutil.rmtree(SCRATCH)
    SCRATCH.mkdir(parents=True)
    for o in ('BMR','B26','A25','HS3','HK2'):
        m=lcdx_case(o,'LC')
        d=copy_case(m,'lc_'+m.name);set_flags(d,{});card=read(d/'card.json')
        c,p,size,sec=verify.verify_case(d,card,fixed)
        assert not any(k.startswith(('hg_','g2_','hr_','spr_')) for k in p['rules']) and p['rules']['evf_rows']>0
        out['lc'].append(dict(case=m.name,opponent=o,records=p['records'],bytes=size))
        m=lcdx_case(o,'LCD',k=(0 if o in ('BMR','A25') else 1))
        d=copy_case(m,'spr_'+m.name);counts,err=to_spr(d);assert err is None,(m.name,err)
        card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed);r=p['rules']
        assert r['hg_records']==p['records'] and r['hr_records']==p['records'] and r['spr_rows']==p['records']==counts['rows'],(m.name,counts)
        assert (r.get('spr_sprint',0),r.get('spr_applied',0),r.get('spr_turn_changed',0),r.get('spr_pitch_changed',0),r.get('spr_offset_nonzero',0))== \
               (counts.get('sprint',0),counts.get('applied',0),counts.get('turn_changed',0),counts.get('pitch_changed',0),counts.get('offset_nonzero',0)),(m.name,counts,r)
        out['spr'].append(dict(case=m.name,opponent=o,records=p['records'],bytes=size,counts=counts,spr={k:v for k,v in r.items() if k.startswith('spr_')},
                               hg_triggered=r['hg_triggered'],hr_hold_applied=r['hr_hold_applied'],hr_hold_delayed=r['hr_hold_delayed'],pd_applied=r['pd_applied'],rc_applied=r['rc_applied']))
    assert sum(x['counts'].get('applied',0) for x in out['spr'])>0 and sum(x['counts'].get('offset_nonzero',0) for x in out['spr'])>0
    assert any(x['spr'].get('spr_race_sprint',0)>0 for x in out['spr'] if x['opponent'] in ('HS3','HK2'))
    R=out['rejections'];hs=SCRATCH/('spr_'+out['spr'][3]['case']);lcb=SCRATCH/('lc_'+out['lc'][0]['case'])
    d=copy_case(hs,'x_opp_bytes');b=read(d/'opponent_binding.json');n=sorted(b['members_sha256'])[0];b['members_sha256'][n]='0'*64
    (d/'opponent_binding.json').write_text(json.dumps(b));R['opponent bytes changed']=rejected(d,read(d/'card.json'),fixed)
    d=copy_case(hs,'x_opp_swap');R['HS3 record as HK2']=rejected(d,set_card(d,opponent='HK2'),fixed)
    d=copy_case(lcb,'x_lc_as_spr');R['LC record as SPR']=rejected(d,set_card(d,variant='SPR'),fixed)
    d=copy_case(hs,'x_spr_as_lc');R['SPR record as LC']=rejected(d,set_card(d,variant='LC'),fixed)
    src=lcdx_case('HS3','LCD',k=1)
    d=copy_case(src,'x_lcd_as_spr');set_flags(d,SPR_FLAGS);set_card(d,variant='SPR');err=recheck(d)
    assert err is not None,'s1_check accepted unmodified LCD rows as SPR';out['rule_check_rejections']['LCD rows without SPR']=err
    good=copy_case(src,'x_good');_,err=to_spr(good);assert err is None,err
    shutil.copyfile(good/'s1_check.json',d/'s1_check.json');R['LCD rows without SPR (old s1_check.json)']=rejected(d,read(d/'card.json'),fixed)
    d=copy_case(good,'x_flag_off');set_flags(d,{'SPRINT':None});R['SPR record without the SPRINT flag']=rejected(d,read(d/'card.json'),fixed)
    for label,t in TS.TAMPER.items():
        d=copy_case(src,'x_'+label.replace(' ','_'));_,err=to_spr(d,t)
        assert err is not None,('s1_check accepted a tampered copy',label)
        out['rule_check_rejections'][label]=err
        shutil.copyfile(good/'s1_check.json',d/'s1_check.json')
        R[label+' (old s1_check.json)']=rejected(d,read(d/'card.json'),fixed)
    assert all(R.values()),{k:v for k,v in R.items() if not v}
    for o in ('HS3','HK2','BMR','B26','A25'):
        out['hunter_pins'][o]=verify.opponent_pins(dict(opponent=o,block='G',variant='SPR'),fixed)==verify.opponent_pins(dict(opponent=o,block='G',variant='LC'),fixed)
    assert all(out['hunter_pins'].values())
    out['status']='passed';out['source_cases']=str(LCDX.relative_to(ROOT))
    save(HERE/'check_test.json',out)
    print(json.dumps(dict(status='passed',lc=len(out['lc']),spr=len(out['spr']),rejections=len(R),
        spr_counts=[(x['opponent'],x['counts'].get('sprint',0),x['counts'].get('applied',0),x['counts'].get('offset_nonzero',0),x['spr'].get('spr_race_sprint',0),x['spr'].get('spr_altitude_median_after120_m')) for x in out['spr']]),ensure_ascii=False))


if __name__=='__main__':main()
