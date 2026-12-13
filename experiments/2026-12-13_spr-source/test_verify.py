"""SPR の Kaggle 側の規則検査（experiments/2026-12-13_spr-screen/helpers の s1_check＋spr_verify）を、LCD 探索の実記録に SPR を当てた写しで確かめる。
新しい対戦0、POST0、Host のみ。出力 verify_checks.json。
(1) apply_spr：LCD 探索（experiments/2026-12-13_lcd-exploration、Kaggle の全行再計算と Host 検査に合格済み）の LCD の実記録（G の HS3・HK2・BMR・B26・A25）の
    各行へ、この dir の adapter の _sprint（候補ZIPに入る本物の関数）を、記録した合法の入力と基底（team_basis・body_basis）から作った stub の座標変換で当て、
    行動（turn・pitch）・判断（decision['spr']・変えた行の applied_turn）・deploy の出力（last_action_obs[0]・[1]・dstDir の水平の向き）を書き直す。
    2つ目の S1 は機体ごとに全行で進める（adapter と同じ）。軌跡は LCD の実記録のまま（SPR で機体の動きが変わることはこの写しでは起きない）。
(2) 写しを SPR のカードで s1_check に通し、通ること・SPR の集計（働いた行・変えた行・避けた行）が当てはめの数と一致すること。LC の実記録はそのまま通ること。
(3) 改変（変えた行の turn をずらす〈deploy の出力も合わせる〉・pitch をずらす・避ける角度の符号を反転・phase を消す・spr の記録を消す・LCD の行のまま SPR として）を
    s1_check が拒むこと。"""
import copy,hashlib,importlib,json,lzma,math,shutil,sys,types
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from common import read,save,sha
SCREEN=ROOT/'experiments/2026-12-13_spr-screen'
LCDX=ROOT/'experiments/2026-12-13_lcd-exploration'
SCRATCH=Path('/private/tmp/claude-501/s/948434886420/scratchpad/spr_verify_test')
_pkg=types.ModuleType('spr_src');_pkg.__path__=[str(HERE/'helpers')];sys.modules['spr_src']=_pkg
adapter=importlib.import_module('spr_src.s1_adapter')
from spr_src.s1_reference import Aircraft,StrikerSwitch
assert adapter.SPRINT is True and adapter.RAID_STRIKER_CLIMB_DELAY_S==60.0 and adapter.STRIKERS==1
sys.path.insert(0,str(SCREEN/'helpers'))
from s1_check import verify as s1_check
assert (SCREEN/'helpers/spr_reference.py').read_bytes()==(HERE/'helpers/spr_reference.py').read_bytes()


def rows_of(path):
    with lzma.open(path,'rt') as f:return [json.loads(x) for x in f]


def lcdx_case(opponent,variant,k=0):
    plan=read(LCDX/'plan.json');n=0
    for job in plan['jobs']:
        root=Path(read(LCDX/'accepted'/(job['id']+'.json'))['output_root'])
        for card in job['cards']:
            if card['variant']==variant and card['block']=='G' and card['opponent']==opponent:
                if n==k:return root/'matches'/card['card_id']
                n+=1
    raise AssertionError((opponent,variant))


class Origin:
    def __init__(self,basis):self.b=basis
    def relBtoP(self,v):return [v[0]*x+v[1]*y for x,y in zip(*self.b)]


class Motion:
    def __init__(self,basis):self.b=basis
    def dirPtoH(self,v,*args):return [sum(a*b for a,b in zip(v,self.b[0])),sum(a*b for a,b in zip(v,self.b[1])),0.]


def aircraft(v):return Aircraft(v['name'],tuple(v['p']),tuple(v['v']),v['ammo'])


def rewrite_output(r,turn):
    """deploy の出力（last_action_obs[0]・dstDir の水平の向き）を turn の値へそろえる（s1_check の expected_az と同じ式）。"""
    delta=r['turn_table'][turn];direction=[math.cos(delta)*a+math.sin(delta)*b for a,b in zip(*r['body_basis'])]
    az=math.atan2(direction[1],direction[0]);r['last_action_obs'][0]=az
    h=math.hypot(r['dstDir'][0],r['dstDir'][1]);r['dstDir']=[h*math.cos(az),h*math.sin(az),r['dstDir'][2]]


def apply_spr(rows):
    """LCD の実記録の行へ SPR を当てた写しと集計（docstring (1)）。"""
    agents={};out=[];c=Counter()
    for row in rows:
        r=copy.deepcopy(row);s=r['input']
        a=agents.setdefault(r['agent'],types.SimpleNamespace(_spr_switch=StrikerSwitch(2),dstAz_relative=True,no_vertical_maneuver=False,use_altitude_command=False))
        a.teamOrigin=Origin(r['team_basis']);a.turnTable=list(r['turn_table']);a.pitchTable=list(r['pitch_table'])
        snap=(s['t'],s['own'],[aircraft(f) for f in s['friends']],aircraft(s['escort']),[(tuple(p),tuple(v)) for p,v in s['enemies']],s['own_mws'])
        before=dict(r['applied_action'])
        result,rec=adapter._sprint(a,snap,r['decision'],before,Motion(r['body_basis']))
        assert not str(rec['reason']).startswith('invalid'),rec
        r['decision']['spr']=rec;r['applied_action']=dict(result)
        c['rows']+=1;c['sprint']+=rec['reason']=='sprint';c['applied']+=rec['applied'];c['offset_nonzero']+=rec['reason']=='sprint' and rec['offset_deg']!=0.
        if rec['applied']:
            r['decision']['applied_turn']=rec['applied_turn']
            if result['turn']!=before['turn']:rewrite_output(r,result['turn']);c['turn_changed']+=1
            if result['pitch']!=before['pitch']:r['last_action_obs'][1]=r['pitch_table'][result['pitch']];c['pitch_changed']+=1
        out.append(r)
    return out,c


def write_stream(d,rows):
    data=b''.join((json.dumps(r,allow_nan=False)+'\n').encode() for r in rows)
    with lzma.open(d/'s1_legal.jsonl.xz','wb') as f:f.write(data)
    m=read(d/'s1_probe_manifest.json')
    m['stream']=dict(m['stream'],uncompressed_bytes=len(data),uncompressed_sha256=hashlib.sha256(data).hexdigest(),compressed_bytes=(d/'s1_legal.jsonl.xz').stat().st_size)
    (d/'s1_probe_manifest.json').write_text(json.dumps(m))


def set_variant(d,variant):
    c=read(d/'card.json');c['variant']=variant;(d/'card.json').write_text(json.dumps(c))


def copy_case(src,name):
    d=SCRATCH/name
    if d.exists():shutil.rmtree(d)
    shutil.copytree(src,d);return d


def to_spr(d,tamper=None):
    """写し d（LCD の実記録）を SPR の記録へ。戻り値は (集計, s1_check の結果か拒んだ理由)。"""
    rows=rows_of(d/'s1_legal.jsonl.xz');out,c=apply_spr(rows)
    if tamper:tamper(out)
    write_stream(d,out);set_variant(d,'SPR')
    try:return c,s1_check(d)
    except (AssertionError,KeyError,ValueError,TypeError) as e:return c,('%s: %s'%(type(e).__name__,e))[:300]


def _first(out,pred):return next(r for r in out if pred(r))


def t_turn(out):
    r=_first(out,lambda r:r['decision']['spr']['applied'] and r['decision']['spr']['applied_turn']!=r['decision']['spr']['in_turn'])
    t=(r['applied_action']['turn']+1)%len(r['turn_table']);r['applied_action']['turn']=t;r['decision']['spr']['applied_turn']=t;r['decision']['applied_turn']=t;rewrite_output(r,t)


def t_pitch(out):
    r=_first(out,lambda r:r['decision']['spr']['applied'] and r['decision']['spr']['applied_pitch']!=r['decision']['spr']['in_pitch'])
    p=(r['applied_action']['pitch']+1)%len(r['pitch_table']);r['applied_action']['pitch']=p;r['decision']['spr']['applied_pitch']=p;r['last_action_obs'][1]=r['pitch_table'][p]


def t_offset(out):
    r=_first(out,lambda r:r['decision']['spr']['reason']=='sprint' and r['decision']['spr']['offset_deg']!=0.);r['decision']['spr']['offset_deg']*=-1


def t_phase(out):
    r=_first(out,lambda r:r['decision']['spr']['phase']=='early');r['decision']['spr']['phase']=None


def t_missing(out):_first(out,lambda r:True)['decision'].pop('spr')


def t_unapplied(out):
    """SPR を当てなかったことにする（記録は残し、行動・出力を LCD の行のまま）。"""
    r=_first(out,lambda r:r['decision']['spr']['applied'] and r['decision']['spr']['applied_turn']!=r['decision']['spr']['in_turn'])
    rec=r['decision']['spr'];r['applied_action']['turn']=rec['in_turn'];r['applied_action']['pitch']=rec['in_pitch'];r['decision']['applied_turn']=rec['in_turn']
    rewrite_output(r,rec['in_turn']);r['last_action_obs'][1]=r['pitch_table'][rec['in_pitch']]


TAMPER={'turn shifted on a sprint row':t_turn,'pitch shifted on a sprint row':t_pitch,'avoidance offset sign flipped':t_offset,'phase removed':t_phase,
        'spr record removed':t_missing,'sprint not applied to the action':t_unapplied}


def main():
    if SCRATCH.exists():shutil.rmtree(SCRATCH)
    SCRATCH.mkdir(parents=True)
    out=dict(spr=[],lc=[],rejections={})
    for o in ('HS3','HK2','BMR','B26','A25'):
        m=lcdx_case(o,'LC');d=copy_case(m,'lc_'+m.name);res=s1_check(d);assert res['status']=='passed' and not any(k.startswith('spr_') for k in res['rules'])
        out['lc'].append(dict(case=m.name,records=res['records']))
        for k in (0,1):
            m=lcdx_case(o,'LCD',k=k);d=copy_case(m,'spr_'+m.name);c,res=to_spr(d)
            assert isinstance(res,dict) and res['status']=='passed',(m.name,res)
            r=res['rules']
            assert (r['spr_rows'],r.get('spr_sprint',0),r.get('spr_applied',0),r.get('spr_turn_changed',0),r.get('spr_pitch_changed',0),r.get('spr_offset_nonzero',0))== \
                   (c['rows'],c['sprint'],c['applied'],c['turn_changed'],c['pitch_changed'],c['offset_nonzero']),(m.name,c,{k:v for k,v in r.items() if k.startswith('spr_')})
            out['spr'].append(dict(case=m.name,opponent=o,records=res['records'],counts=dict(c),spr={k:v for k,v in r.items() if k.startswith('spr_')}))
    tot=Counter()
    for x in out['spr']:tot.update(x['counts'])
    assert tot['applied']>0 and tot['turn_changed']>0 and tot['pitch_changed']>0 and tot['offset_nonzero']>0,tot
    src=lcdx_case('HS3','LCD',k=0)
    d=copy_case(src,'x_lcd_as_spr');set_variant(d,'SPR')
    try:s1_check(d);out['rejections']['LCD rows as SPR']=False
    except (AssertionError,KeyError,ValueError,TypeError) as e:out['rejections']['LCD rows as SPR']=('%s: %s'%(type(e).__name__,e))[:300]
    for label,t in TAMPER.items():
        d=copy_case(src,'x_'+label.replace(' ','_'));_,res=to_spr(d,t)
        out['rejections'][label]=False if isinstance(res,dict) else res
    assert all(out['rejections'].values()),{k:v for k,v in out['rejections'].items() if not v}
    save(HERE/'verify_checks.json',dict(status='passed',totals=dict(tot),cases=out['spr'],lc_cases=out['lc'],rejections=out['rejections'],
         s1_check_sha256=sha(SCREEN/'helpers/s1_check.py'),spr_verify_sha256=sha(SCREEN/'helpers/spr_verify.py'),adapter_sha256=sha(HERE/'helpers/s1_adapter.py'),
         test_sha256=sha(Path(__file__)),source_cases=str(LCDX.relative_to(ROOT)),posts=0,
         not_checked='trajectories change under SPR on Kaggle; the first job of the screen checks the native rows'))
    print(json.dumps(dict(status='passed',totals=dict(tot),rejections=len(out['rejections'])),ensure_ascii=False))


if __name__=='__main__':main()
