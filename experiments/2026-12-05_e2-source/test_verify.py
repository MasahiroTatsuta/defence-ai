"""e2_verify の検査（Hostのみ、新しい対戦0）。stdlibのみ。
1. L2の実記録（V3の L2×BMR の全32試合と、L2探索〈11/27〉の先頭2jobの L2 の試合〈相手 B26・A25、H の相手 Q1〉）に、
   E2をこの検査の中で当てはめた行（e1 の記録を足し、E2が当たった行は target を0へ）を作り、e2_verify.check_match(·,'E2L') が合格すること、
   L2の部分の集計が l2_verify.check_match(元の行,'L2',630.0) と完全一致すること、E2の集計が当てはめの数と一致すること。
   当てはめは s3_reference.decide_escort（adapterと同じ判定）で作り、この検査の中で独立に書いた式（相手護衛の特徴の数値と3次元距離）と全行で照合する。
2. 違反（記録の改変）を必ず拒否すること。
3. 見込み（判定に使わない）：上の実記録での、E2が当たった行の1試合平均（相手ごと）と、30〜40kmで当たった行。
出力 verify_checks.json。"""
import copy,json,lzma,math,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE/'verify'))
import e2_verify as e2
import l2_verify
import s3_reference as s3
import verify_reference as vr
from s1_reference import is_escort_track
from common import save,sha
LIMIT=30000.0


def rows(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def matches(run_dir,variants,limit_jobs):
    plan=json.loads((run_dir/'plan.json').read_text());out=[]
    for job in plan['jobs'][:limit_jobs]:
        rep=json.loads((run_dir/'accepted'/(job['id']+'.json')).read_text());root=Path(rep['output_root'])
        for card in job['cards']:
            if card['variant'] in variants:out.append((card,root/'matches'/card['card_id']/'s1_legal.jsonl.xz'))
    return out


def indep(row):
    """独立の式：S1の役割があり、L2の後の target が相手護衛の特徴を満たす航跡を指し、3次元距離が30kmを越えるなら0にする"""
    d=row['decision'];inp=row['input'];k=d['q1']['applied_target'];strikers=d.get('strikers')
    if strikers is None or k==0 or k>min(len(inp['enemies']),vr.MAX_ENEMY):return False,None
    p,v=inp['enemies'][k-1];me,=[f for f in inp['friends'] if f['name']==inp['own']]
    esc=105000.<=p[0]<=155000. and 9500.<=-p[2]<=10500. and 180.<=math.hypot(v[0],v[1])<=330.
    return esc and math.dist(me['p'],p)>LIMIT,(math.dist(me['p'],p) if esc else None)


def apply_e2(row):
    d=row['decision'];inp=row['input'];applied=dict(row['applied_action']);before=applied['target']
    assert d['q1']['applied_target']==before and 'e1' not in d
    me,=[f for f in inp['friends'] if f['name']==inp['own']]
    enemies=[(tuple(p),tuple(v)) for p,v in inp['enemies']]
    got=s3.decide_escort(before,d.get('strikers'),tuple(me['p']),enemies,vr.MAX_ENEMY,is_escort_track,LIMIT)
    rec=dict(applied=got['applied'],nn_target=before,applied_target=got['applied_target'],range=got['range'],escort_track=got['escort_track'],reason=got['reason'],limit=LIMIT)
    applied['target']=rec['applied_target']
    return dict(row,decision=dict(d,e1=rec),applied_action=applied),rec


def expect_violation(label,rs):
    try:e2.check_match(rs,'E2L')
    except e2.Violation as e:return str(e)[:160]
    raise AssertionError('mutation accepted: '+label)


def mutants(e2rows):
    """E2が当たった行 i・30km以内の相手護衛を狙う行 j・相手護衛でない航跡を狙う行 k を選んで記録を改変する"""
    i=next(n for n,r in enumerate(e2rows) if r['decision']['e1']['applied'])
    j=next((n for n,r in enumerate(e2rows) if r['decision']['e1']['reason']=='escort within range'),None)
    k=next(n for n,r in enumerate(e2rows) if r['decision']['e1']['reason']=='not an escort track')
    out={}
    def edit(n,fn):
        rs=copy.deepcopy(e2rows);fn(rs[n]);return rs
    def zero(r):
        r['decision']['e1'].update(applied=True,applied_target=0,reason='hold fire on a distant escort track');r['applied_action']['target']=0
    out['E2 applied to a non-escort track']=expect_violation('a',edit(k,zero))
    if j is not None:out['E2 applied to an escort within 30 km']=expect_violation('b',edit(j,zero))
    def keep(r):
        b=r['decision']['e1']['nn_target'];r['decision']['e1'].update(applied=False,applied_target=b,reason='escort within range');r['applied_action']['target']=b
    out['E2 missing on an escort beyond 30 km']=expect_violation('c',edit(i,keep))
    out['applied target differs from the e1 record']=expect_violation('d',edit(i,lambda r:r['applied_action'].update(target=r['decision']['e1']['nn_target'])))
    out['limit 40 km recorded']=expect_violation('e',edit(k,lambda r:r['decision']['e1'].update(limit=40000.0)))
    out['missing e1 record']=expect_violation('f',edit(k,lambda r:r['decision'].pop('e1')))
    out['nn_target altered (E2 input is not the L2 output)']=expect_violation('g',edit(k,lambda r:r['decision']['e1'].update(nn_target=r['decision']['e1']['nn_target']+1)))
    out['range altered']=expect_violation('h',edit(i,lambda r:r['decision']['e1'].update(range=r['decision']['e1']['range']+50.)))
    out['escort flag altered']=expect_violation('i',edit(k,lambda r:r['decision']['e1'].update(escort_track=True)))
    out['reason altered']=expect_violation('j',edit(i,lambda r:r['decision']['e1'].update(reason='escort within range')))
    out['invalid record that still changes the target']=expect_violation('k',edit(i,lambda r:r['decision']['e1'].update(reason='invalid: test',limit=None)))
    out['S3 altitude key in the record']=expect_violation('l',edit(k,lambda r:r['decision']['e1'].update(altitude=2000.0)))
    out['turn changed on an E2 row']=expect_violation('m',edit(i,lambda r:r['applied_action'].update(turn=(r['applied_action']['turn']+1)%11)))
    out['limit recorded as True']=expect_violation('n',edit(k,lambda r:r['decision']['e1'].update(limit=True)))
    return out


def main():
    cases=[(c,p,'V3') for c,p in matches(ROOT/'experiments/2026-12-05_v3-screen',('L2',),8)]
    cases+=[(c,p,'L2E') for c,p in matches(ROOT/'experiments/2026-11-27_l2-exploration',('L2',),2)]
    assert len(cases)>=50,len(cases)
    summary=dict(matches=0,rows=0,e2_applied=0,by_opponent={});mut=None
    for card,path,src in cases:
        rs=rows(path);base=l2_verify.check_match(rs,'L2',630.0)
        e2rows=[];applied=0;band=0;striker=0
        for r in rs:
            nr,rec=apply_e2(r);e2rows.append(nr)
            want,dist=indep(r)
            assert rec['applied']==want,(card['card_id'],r['input']['own'],rec,dist)   # 当てはめと独立の式が全行で一致
            if dist is not None:assert abs(rec['range']-dist)<=1e-9*dist
            applied+=rec['applied'];band+=rec['applied'] and rec['range']<=40000.;striker+=rec['applied'] and r['input']['own'] in (r['decision'].get('strikers') or [])
        got=e2.check_match(e2rows,'E2L')
        assert {k:got[k] for k in base}==base,card['card_id']   # L2の部分の集計が元と完全一致
        assert got['e2_records']==len(rs) and got['e2_applied']==applied and got['e2_band_30_40_applied']==band and got['e2_striker_applied']==striker,(card['card_id'],got)
        assert got['e2_invalid']==got['e2_boundary']==0,(card['card_id'],got)
        summary['matches']+=1;summary['rows']+=len(rs);summary['e2_applied']+=applied
        key=card['opponent'] if card['block'] in ('G','V') else 'H_vs_'+card['opponent']   # V3 のカードは block 'V'
        o=summary['by_opponent'].setdefault(key,dict(matches=0,e2_applied=0,band_30_40=0,striker_applied=0,escort_target_rows=0,kept_within=0));o['matches']+=1
        o['e2_applied']+=applied;o['band_30_40']+=band;o['striker_applied']+=striker;o['escort_target_rows']+=got['e2_escort_target_rows'];o['kept_within']+=got['e2_kept_within']
        if mut is None and applied>0 and any(r['decision']['e1']['reason']=='escort within range' for r in e2rows):mut=mutants(e2rows);mut_card=card['card_id']
    assert mut is not None and len(mut)==14,mut
    for o in summary['by_opponent'].values():
        for k in ('e2_applied','band_30_40','striker_applied','escort_target_rows','kept_within'):o[k+'_per_match']=o[k]/o['matches']
    try:e2.check_match([],'L2');raise AssertionError
    except ValueError:pass
    checks=dict(status='passed',real_record_transform=summary,mutants_rejected=mut,mutant_card=mut_card,
                note='実記録は L2（V3：相手BMR、L2探索：相手B26・A25とHの相手Q1）。当てはめは s3_reference.decide_escort（上限30km）で作り、独立の式と全行で一致を確かめた。',
                performance_claimed=False,
                files_sha256={n:sha(HERE/n) for n in ('test_verify.py','verify/e2_verify.py','verify/s3_reference.py','verify/l2_verify.py')})
    save(HERE/'verify_checks.json',checks);print(json.dumps({k:v for k,v in checks.items() if k!='files_sha256'},ensure_ascii=False)[:3000])

if __name__=='__main__':main()
