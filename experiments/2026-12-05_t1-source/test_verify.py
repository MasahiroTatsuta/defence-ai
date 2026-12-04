"""t1_verify の検査（Hostのみ、新しい対戦0）。stdlibのみ。
1. G2追試の実記録（G2Hの腕）に、T1をこの検査の中で当てはめた行（t1 の記録を足し、T1が当たった突破役の行は pitch と g2 の nn_pitch/applied_pitch を
   T1の後の値へ）を作り、t1_verify.check_match(·,'T1') が合格すること、G2Hの部分の集計が g2_verify.check_match(元の行,'G2H') と完全一致すること、
   T1の集計が当てはめの数と一致すること。
2. 違反（記録の改変）を必ず拒否すること。境界の受け入れの条件（near_band・near_threat_boundary・_consistent）を単体で確かめること。
3. 見込み（判定に使わない）：V1のS3×BMR・BMF・BMAの実記録で、S3(a)が当たった行のうちT1の条件が成り立つ行の1試合平均。
出力 verify_checks.json。"""
import copy,json,lzma,math,statistics,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE/'verify'))
import t1_verify as tv
import g2_verify
import t1_reference as t1
from s1_reference import is_escort_track
from common import save,sha

def rows(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]

def matches(run_dir,variants,limit_jobs):
    plan=json.loads((run_dir/'plan.json').read_text());out=[]
    for job in plan['jobs'][:limit_jobs]:
        rep=json.loads((run_dir/'accepted'/(job['id']+'.json')).read_text());root=Path(rep['output_root'])
        for card in job['cards']:
            if card['variant'] in variants:out.append((card,root/'matches'/card['card_id']/'s1_legal.jsonl.xz'))
    return out

def own_p(row):
    me=[f for f in row['input']['friends'] if f['name']==row['input']['own']];assert len(me)==1;return tuple(float(x) for x in me[0]['p'])

def apply_t1(row):
    d=row['decision'];s3=d['s3'];g2=d['g2'];inp=row['input']
    rec=t1.decide(s3.get('applied') is True,s3['applied_pitch'],own_p(row),[(tuple(p),tuple(v)) for p,v in inp['enemies']],is_escort_track,row['pitch_table'])
    rec=dict(rec,s3_pitch=s3['applied_pitch']);nd=dict(d,t1=rec);applied=dict(row['applied_action'])
    assert g2['nn_pitch']==s3['applied_pitch']
    if rec['applied']:
        assert g2.get('applied') is not True
        nd['g2']=dict(g2,nn_pitch=rec['applied_pitch'],applied_pitch=rec['applied_pitch']);applied['pitch']=rec['applied_pitch']
    return dict(row,decision=nd,applied_action=applied),rec['applied']

def expect_violation(label,rs):
    try:tv.check_match(rs,'T1')
    except tv.Violation as e:return str(e)[:160]
    raise AssertionError('mutation accepted: '+label)

def mutants(t1rows):
    """T1が当たった行 i・S3(a)が当たったがT1の条件が無い行 j・S3(a)が当たっていない行 k を選んで記録を改変する"""
    i=next(n for n,r in enumerate(t1rows) if r['decision']['t1']['applied'] and r['decision']['t1']['applied_pitch']!=r['decision']['t1']['s3_pitch'])
    j=next(n for n,r in enumerate(t1rows) if r['decision']['s3'].get('applied') is True and not r['decision']['t1']['applied'])
    k=next(n for n,r in enumerate(t1rows) if r['decision']['s3'].get('applied') is not True and r['decision']['t1']['reason']=='S3(a) not applied' and r['decision']['g2'].get('applied') is not True)
    table=t1rows[k]['pitch_table'];out={}
    def edit(n,fn):
        rs=copy.deepcopy(t1rows);fn(rs[n]);return rs
    def set_pitch(r,p):
        r['applied_action']['pitch']=p;r['decision']['g2']['nn_pitch']=p;r['decision']['g2']['applied_pitch']=p
    def descend_k(r):
        alt=-own_p(r)[2];p=t1.pitch_index(table,alt);c=t1.pitch_command_deg(alt)
        r['decision']['t1'].update(applied=True,applied_pitch=p,command_deg=c,threats=1,reason=tv.APPLIED_REASON);set_pitch(r,p)
    out['descent where S3(a) did not apply']=expect_violation('a',edit(k,descend_k))
    def descend_j(r):
        alt=-own_p(r)[2];p=t1.pitch_index(table,alt);c=t1.pitch_command_deg(alt)
        r['decision']['t1'].update(applied=True,applied_pitch=p,command_deg=c,threats=1,reason=tv.APPLIED_REASON);set_pitch(r,p)
    out['descent without a high threat']=expect_violation('b',edit(j,descend_j))
    def skip_i(r):
        s=r['decision']['t1']['s3_pitch'];r['decision']['t1'].update(applied=False,applied_pitch=s,reason='no high threat');set_pitch(r,s)
    out['missing descent under a high threat']=expect_violation('c',edit(i,skip_i))
    def wrong_cmd(r):
        p=table.index(min(table,key=lambda x:abs(x-math.radians(-10.))));r['decision']['t1'].update(applied_pitch=p,command_deg=-10.);set_pitch(r,p)
    out['wrong command (-10 deg)']=expect_violation('d',edit(i,wrong_cmd))
    out['threat count off by one']=expect_violation('e',edit(i,lambda r:r['decision']['t1'].update(threats=r['decision']['t1']['threats']+1)))
    out['applied pitch differs from the t1 record']=expect_violation('f',edit(i,lambda r:r['applied_action'].update(pitch=r['decision']['t1']['s3_pitch'])))
    out['g2 input is not the T1 output']=expect_violation('g',edit(i,lambda r:r['decision']['g2'].update(nn_pitch=r['decision']['t1']['s3_pitch'])))
    out['missing t1 record']=expect_violation('h',edit(j,lambda r:r['decision'].pop('t1')))
    out['s3_pitch differs from S3(a)']=expect_violation('i',edit(j,lambda r:r['decision']['t1'].update(s3_pitch=(r['decision']['t1']['s3_pitch']+1)%len(table))))
    out['descent outside the pitch table']=expect_violation('j',edit(i,lambda r:(r['decision']['t1'].update(applied_pitch=len(table)),set_pitch(r,len(table)))))
    out['nearest range altered']=expect_violation('k',edit(i,lambda r:r['decision']['t1'].update(nearest_range=r['decision']['t1']['nearest_range']+1.0)))
    def target_i(r):
        r['applied_action']['target']=(r['applied_action']['target']+1)%6
    out['target changed on a T1 row']=expect_violation('l',edit(i,target_i))
    def under_mws(r):
        r['input']['own_mws']=True
    out['descent recorded under own MWS']=expect_violation('m',edit(i,under_mws))
    return out

def unit_checks():
    n=0
    assert tv.near_band(6000.-250.) and tv.near_band(6000.+1500.) and not tv.near_band(6000.) and not tv.near_band(9000.);n+=1
    own=(0.,0.,-12000.);v=(-400.,0.,0.)
    assert tv.near_threat_boundary(own,[((80000.,0.,-12000.),v)]) and tv.near_threat_boundary(own,[((50000.,0.,-6000.),v)]);n+=1
    assert not tv.near_threat_boundary(own,[((50000.,0.,-9000.),v)]) and not tv.near_threat_boundary(own,[((math.nan,0.,-9000.),v)]);n+=1
    assert tv.near_threat_boundary(own,[((105000.,0.,-10000.),(0.,250.,0.))]) and tv.near_threat_boundary(own,[((120000.,0.,-10000.),(0.,330.,0.))]);n+=1
    table=[math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15)]
    good=dict(applied=True,reason=tv.APPLIED_REASON,threats=1,command_deg=-30.,applied_pitch=1)
    assert tv._consistent(good,5,12000.,table) and not tv._consistent(dict(good,applied_pitch=2),5,12000.,table) and not tv._consistent(dict(good,threats=0),5,12000.,table);n+=1
    assert tv._consistent(dict(applied=False,applied_pitch=5,reason='no high threat'),5,12000.,table) and not tv._consistent(dict(applied=False,applied_pitch=4,reason='no high threat'),5,12000.,table);n+=1
    try:tv.check_match([],'G2H');raise AssertionError
    except ValueError:n+=1
    return n

def projection():
    """V1のS3の腕×BMF・BMR・BMA（各24試合）：S3(a)が当たった行・そのうちT1の条件が成り立つ行の1試合平均"""
    run=ROOT/'experiments/2026-12-03_v1-screen';out={}
    for card,path in matches(run,('S3',),12):
        rs=rows(path);s3rows=[r for r in rs if (r['decision'].get('s3') or {}).get('applied') is True]
        hit=0
        for r in s3rows:
            rec=t1.decide(True,r['decision']['s3']['applied_pitch'],own_p(r),[(tuple(p),tuple(v)) for p,v in r['input']['enemies']],is_escort_track,r['pitch_table'])
            hit+=rec['applied']
        o=out.setdefault(card['opponent'],dict(matches=0,s3_rows=0,t1_rows=0,per_match=[]))
        o['matches']+=1;o['s3_rows']+=len(s3rows);o['t1_rows']+=hit;o['per_match'].append(hit)
    for o in out.values():
        pm=o.pop('per_match');o['s3_rows_per_match']=o['s3_rows']/o['matches'];o['t1_rows_per_match']=o['t1_rows']/o['matches']
        o['t1_rows_per_match_min']=min(pm);o['t1_rows_per_match_median']=statistics.median(pm);o['matches_below_10']=sum(x<10 for x in pm)
    return out

def main():
    run=ROOT/'experiments/2026-12-04_g2-confirmation';cases=matches(run,('G2H',),2)
    assert len(cases)>=30,len(cases)
    summary=dict(matches=0,rows=0,t1_applied=0,t1_changed=0,by_opponent={});mut=None
    for card,path in cases:
        rs=rows(path);base=g2_verify.check_match(rs,'G2H')
        t1rows=[];applied=0
        for r in rs:
            nr,a=apply_t1(r);t1rows.append(nr);applied+=a
        got=tv.check_match(t1rows,'T1')
        assert {k:got[k] for k in base}==base,card['card_id']   # G2Hの部分の集計が元と完全一致
        assert got['t1_records']==len(rs) and got['t1_applied']==applied and got['t1_invalid']==got['t1_boundary']==0,(card['card_id'],got)
        assert got['t1_s3_rows']==base['s3_applied']
        summary['matches']+=1;summary['rows']+=len(rs);summary['t1_applied']+=applied;summary['t1_changed']+=got['t1_changed']
        o=summary['by_opponent'].setdefault(card['opponent'],dict(matches=0,t1_applied=0));o['matches']+=1;o['t1_applied']+=applied
        if mut is None and got['t1_changed']>0:mut=mutants(t1rows);mut_card=card['card_id']
    assert mut is not None and len(mut)==13,mut
    for o in summary['by_opponent'].values():o['t1_applied_per_match']=o['t1_applied']/o['matches']
    units=unit_checks();proj=projection()
    checks=dict(status='passed',real_record_transform=summary,mutants_rejected=mut,mutant_card=mut_card,unit_checks=units,
                v1_S3_projection_not_a_criterion=proj,performance_claimed=False,
                files_sha256={n:sha(HERE/n) for n in ('test_verify.py','verify/t1_verify.py','verify/t1_reference.py','verify/g2_verify.py')})
    save(HERE/'verify_checks.json',checks);print(json.dumps({k:v for k,v in checks.items() if k!='files_sha256'},ensure_ascii=False)[:3000])

if __name__=='__main__':main()
