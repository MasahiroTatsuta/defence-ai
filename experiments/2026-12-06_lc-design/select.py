"""LC（L2＋探索を通った因子の組み合わせ）の因子を、事前に固定した規則（design.md 3章）で選ぶ。
4つの探索（E2L・LF・PDL・RCL、どれも L2＋旗1つ、判定J3、660戦）の analysis.json を読み、
各探索が完了・判定済みで、判定式のSHAが凍結時の release.json と一致し、records.json のSHAが analysis.json と一致することを確かめてから、
判定が superior か noninferior で、M の点推定が正の因子を選ぶ。4つのどれかが未判定なら何も書かずに止まる。
出力 selection.json（選んだ因子・旗・件数による次の手順）。新しい対戦0、POST0。"""
import hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FACTORS=(  # 因子, 探索dir, 候補の腕, 候補の旗（L2の旗に足すもの）, 仕組みの確認の基準（各探索の先頭jobの関門と同じ値）, その数を持つ judge の欄
    ('E2','experiments/2026-12-05_e2-exploration','E2L',dict(ESCORT_RANGE_HOLD=True,ESCORT_RANGE_M=30000.0),20.0,'e2_rows_per_match'),
    ('EVF','experiments/2026-12-05_evf-exploration','LF',dict(EVASION_FAST=True),1.0,'early_per_match'),
    # 2026-12-06 の直し（4つの探索のどの判定も出る前）：PD探索は先頭jobの関門で終わり（候補の adapter の欠陥、判定なし）、
    # 直した候補の PD2 探索（同じ規則・同じ判定式・新しい seed）の判定で読む。experiments/2026-12-06_pd2-design/design.md 4章
    ('PD','experiments/2026-12-06_pd2-exploration','PDL',dict(POST_LAUNCH_DRAG=True),5.0,'pd_rows_per_match'),
    ('RC','experiments/2026-12-06_rc-exploration','RCL',dict(SHOT_RANGE_CAP=True),10.0,'rc_rows_per_match'),
)
L2_FLAGS=dict(STRIKERS=1,INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,
              SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=630.0)


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):return json.loads(Path(p).read_text())


def one(name,d,cand,flags,threshold,key):
    d=ROOT/d
    a=read(d/'analysis.json')
    rel=read(d/'release.json')
    assert a['stage']=='exploration' and a['status']=='analyzed' and a['matches']==660,(name,a['stage'],a['status'],a['matches'])
    assert a['judge_SHA256']==rel['judge']['sha256']==sha(ROOT/rel['judge']['path']),name
    assert a['records_SHA256']==sha(d/'records.json'),name
    j=a['judge'];assert j['cand']==cand and j['base']=='L2' and j['stage']=='exploration',(name,j['cand'],j['base'])
    if name=='EVF':
        p=read(d/'pair.json');assert p['base']=='L2' and p['cand']=='LF',p
    assert a['verdict']==j['verdict'] and a['verdict'] in ('superior','noninferior','stop_'+cand),(name,a['verdict'])
    m=float(j['M']['mean'])
    chosen=a['verdict'] in ('superior','noninferior') and m>0
    return dict(factor=name,dir=str(d.relative_to(ROOT)),cand=cand,verdict=a['verdict'],M=j['M'],lower_95=j['lower_95'],flags=flags,
                mechanism_threshold=threshold,mechanism_value=j.get(key),chosen=chosen,analysis_SHA256=sha(d/'analysis.json'))


def main():
    missing=[n for n,d,*_ in FACTORS if not (ROOT/d/'analysis.json').exists()]
    if missing:
        print('not all four explorations are judged yet:',missing);sys.exit(2)
    rows=[one(*f) for f in FACTORS]
    chosen=[r for r in rows if r['chosen']]
    flags=dict(L2_FLAGS)
    for r in chosen:flags.update(r['flags'])
    nxt=('build LC = L2 + the chosen factors; exploration 660 with new seeds (design.md 4)' if len(chosen)>=2 else
         'no LC: the single chosen factor follows its own design (independent confirmation 880)' if len(chosen)==1 else
         'no LC: next idea')
    out=dict(status='selected',rule='design.md section 3 (fixed 2026-12-06 before any of the four verdicts)',factors=rows,
             chosen=[r['factor'] for r in chosen],lc_flags=flags if len(chosen)>=2 else None,next=nxt,
             design_SHA256=sha(HERE/'design.md'),select_SHA256=sha(Path(__file__)))
    (HERE/'selection.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n')
    print(json.dumps(dict(chosen=out['chosen'],next=nxt,verdicts={r['factor']:(r['verdict'],round(r['M']['mean'],4)) for r in rows}),ensure_ascii=False))


if __name__=='__main__':main()
