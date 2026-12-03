"""G2HのHost検査器（verify/g2_verify.py と、切り替え時刻を引数にした verify/l2_verify.py・verify/s3_verify.py）を実記録で確かめる。新しい対戦0。
(1) S3探索の実記録（S3・Q2の腕、切り替え630秒）：引数にした s3_verify は、S3探索の s3_verify（元のbytes、別プロセス）と同じ結果を返す。
(2) V2の実記録の腕S3G（S3のadapterで切り替え0秒）：g2_verify 'S3G' が通り、元の s3_verify（630秒）は l2 の記録の食い違いで拒否する。
(3) V2の実記録の腕L1（L1の候補ZIP）：g2_verify 'L1' が通る。
(4) その実記録へ、この検査内で独立に書いたG2Hの規則（守り役で自機MWSが無い行の pitch を高度12,000m保持の指令へ）を重ねた行：'G2H'・'L1H' が通る。
(5) 重ねた行を壊した違反（守り役でない行・自機MWS中・突破役への適用、指令の番号・記録の食い違い、記録の欠け・土台への混入など）をすべて拒否する。
合格したら verify_checks.json を書く。"""
import copy,json,lzma,math,subprocess,sys
from pathlib import Path
from common import HERE,ROOT,save,sha
sys.path.insert(0,str(HERE/'verify'))
import g2_verify
import verify_reference as vr
S3_EXPLORATION=ROOT/'experiments/2026-12-01_s3-exploration'
V2=ROOT/'experiments/2026-12-03_v2-screen'
PITCH_DEG=None


def rows_of(dest):
    return [json.loads(l) for l in lzma.open(Path(dest)/'s1_legal.jsonl.xz')]


def matches(run_dir,variants,limit=None):
    out=[]
    for m in sorted(Path(run_dir).glob('runs/*/job01/recovered/files/*/matches/*')):
        card=json.loads((m/'card.json').read_text())
        if card['variant'] in variants and (m/'s1_legal.jsonl.xz').exists():out.append((m,card))
    return out[:limit] if limit else out


def independent_command(alt):
    e=12000.-alt
    return 10. if e>1500. else 5. if e>250. else 0. if e>=-250. else -5. if e>=-1500. else -10.


def overlay(rows,family):
    """独立のG2Hの規則を実記録の行へ重ねる。守り役は l1 の記録（実記録の adapter が計算したもの。L1の規則の検査は土台の検査器が全行で行う）。"""
    out=[];n=0
    for r in rows:
        r=copy.deepcopy(r);inp=r['input'];d=r['decision'];own=inp['own']
        before=d['s3']['applied_pitch'] if family=='S3' else r['nn_action']['pitch']
        me=[f for f in inp['friends'] if f['name']==own];alt=-float(me[0]['p'][2])
        l1=d.get('l1');guard=None if l1 is None or str(l1.get('reason')).startswith('invalid') else l1.get('guard')
        rec=dict(applied=False,nn_pitch=before,applied_pitch=before,guard=guard,altitude=alt,command_deg=None,reason=None)
        if guard is None:rec['reason']='no guard'
        elif guard!=own:rec['reason']='not the guard'
        elif inp.get('own_mws') is None:rec['reason']='unknown own MWS'
        elif inp['own_mws']:rec['reason']='own MWS'
        else:
            c=independent_command(alt);want=math.radians(c)
            hits=[i for i,v in enumerate(r['pitch_table']) if abs(v-want)<=1e-9]
            assert len(hits)==1,(c,r['pitch_table'])
            rec.update(applied=True,applied_pitch=hits[0],command_deg=c,reason='guard altitude hold');n+=1
        r['applied_action']=dict(r['applied_action'],pitch=rec['applied_pitch']);d['g2']=rec
        out.append(r)
    return out,n


def rejects(rows,arm):
    try:g2_verify.check_match(rows,arm)
    except vr.Violation:return True
    return False


def original_s3_verify(dests):
    code=("import json,lzma,sys;sys.path.insert(0,sys.argv[1]);import s3_verify\n"
          "out=[]\n"
          "for d,arm in zip(sys.argv[2::2],sys.argv[3::2]):\n"
          " rows=[json.loads(l) for l in lzma.open(d+'/s1_legal.jsonl.xz')];out.append(s3_verify.check_match(rows,arm))\n"
          "print(json.dumps(out))\n")
    args=[str(S3_EXPLORATION/'helpers')]+[x for d,arm in dests for x in (str(d),arm)]
    return json.loads(subprocess.run([sys.executable,'-B','-c',code,*args],check=True,capture_output=True,text=True).stdout)


def original_rejects_switch_zero(dest):
    code=("import json,lzma,sys;sys.path.insert(0,sys.argv[1]);import s3_verify,verify_reference as vr\n"
          "rows=[json.loads(l) for l in lzma.open(sys.argv[2]+'/s1_legal.jsonl.xz')]\n"
          "try:s3_verify.check_match(rows,'S3');print('accepted')\n"
          "except vr.Violation as e:print('rejected:'+str(e)[:200])\n")
    return subprocess.run([sys.executable,'-B','-c',code,str(S3_EXPLORATION/'helpers'),str(dest)],check=True,capture_output=True,text=True).stdout.strip()


def main():
    checks={}
    # (1) 630秒：引数にした s3_verify と元の s3_verify が同じ結果（S3・Q2の腕、S3探索の先頭jobから）
    s3m=matches(S3_EXPLORATION,('S3','Q2'),limit=None)
    picked=[x for x in s3m if 'exploration_J00_' in x[0].name][:12]
    assert len(picked)==12
    want=original_s3_verify([(d,c['variant']) for d,c in picked])
    import s3_verify as new_s3
    for (d,c),w in zip(picked,want):
        got=json.loads(json.dumps(new_s3.check_match(rows_of(d),c['variant'])))
        assert got==w,(d.name,{k:(got.get(k),w.get(k)) for k in set(got)|set(w) if got.get(k)!=w.get(k)})
    checks['switch_630_equals_S3_exploration_verifier']=len(picked)
    # (2)(3) V2の実記録：S3G・L1 が通る。元の s3_verify はS3G（切り替え0秒）を拒否する
    s3g=matches(V2,('S3G',));l1m=matches(V2,('L1',))
    assert s3g and l1m
    base={}
    for d,c in s3g:
        r=g2_verify.check_match(rows_of(d),'S3G');base[d.name]=r
        assert r['g2_records']==0 and r['guard_eligible_rows']>0 and r['l2_applied_before_switch']==0 and r['l1_applied']>0,(d.name,r)
    assert original_rejects_switch_zero(s3g[0][0]).startswith('rejected:')
    for d,c in l1m:
        r=g2_verify.check_match(rows_of(d),'L1');base[d.name]=r
        assert r['g2_records']==0 and r['guard_eligible_rows']>0 and r['l1_applied']>0,(d.name,r)
    checks['V2_real_S3G_matches_pass']=len(s3g);checks['V2_real_L1_matches_pass']=len(l1m)
    checks['original_630_verifier_rejects_S3G']=True
    elig=[base[d.name]['guard_eligible_rows'] for d,_ in s3g+l1m];alts=[a for d,_ in s3g+l1m for a in base[d.name]['guard_eligible_altitudes_after_180s']]
    checks['baseline_guard_eligible_rows_per_match']=dict(mean=sum(elig)/len(elig),min=min(elig),max=max(elig))
    import statistics as st
    checks['baseline_guard_altitude_median_after_180s_m']=st.median(alts)
    # (4) 独立の規則を重ねた行：G2H・L1H が通る
    applied={}
    for arm,family,ms in (('G2H','S3',s3g),('L1H','L1',l1m)):
        for d,c in ms:
            rows,n=overlay(rows_of(d),family)
            r=g2_verify.check_match(rows,arm)
            assert r['g2_applied']==n==base[d.name]['guard_eligible_rows'] and r['g2_records']==len(rows) and r['g2_invalid']==0,(d.name,r['g2_applied'],n)
            assert r['g2_altitude_median_after_180s'] is None or r['g2_applied_altitudes_after_180s']==base[d.name]['guard_eligible_altitudes_after_180s']
            applied[d.name]=n
        checks[arm+'_overlay_matches_pass']=len(ms)
    checks['overlay_applied_rows']=applied
    # (5) 違反を拒否する（S3系統・L1系統の両方で）
    vio={}
    for arm,family,(d,c) in (('G2H','S3',s3g[0]),('L1H','L1',l1m[0])):
        rows,n=overlay(rows_of(d),family)
        idx_guard=next(i for i,r in enumerate(rows) if r['decision']['g2']['applied'] and r['decision']['g2']['applied_pitch']!=r['decision']['g2']['nn_pitch'])
        idx_other=next(i for i,r in enumerate(rows) if r['decision']['g2']['reason']=='not the guard')
        idx_striker=next(i for i,r in enumerate(rows) if r['decision'].get('strikers') and r['input']['own'] in r['decision']['strikers'])
        idx_mws=next((i for i,r in enumerate(rows) if r['decision']['g2']['reason']=='own MWS'),None)
        def mutate(i,fn):
            rr=copy.deepcopy(rows);fn(rr[i]);return rr
        def force(r,pitch=None):
            g=r['decision']['g2'];alt=g['altitude'];c=independent_command(alt);p=[k for k,v in enumerate(r['pitch_table']) if abs(v-math.radians(c))<=1e-9][0] if pitch is None else pitch
            g.update(applied=True,applied_pitch=p,command_deg=c,reason='guard altitude hold');r['applied_action']['pitch']=p
        cases={'hold on a non-guard row':mutate(idx_other,force),
               'hold on the striker':mutate(idx_striker,lambda r:(r['decision']['g2'].update(guard=r['input']['own']),force(r))),
               'wrong pitch index':mutate(idx_guard,lambda r:force(r,pitch=(r['decision']['g2']['applied_pitch']+1)%len(r['pitch_table']))),
               'applied pitch differs from the record':mutate(idx_guard,lambda r:r['applied_action'].update(pitch=r['decision']['g2']['nn_pitch'])),
               'record says kept but pitch changed':mutate(idx_guard,lambda r:r['decision']['g2'].update(applied=False,reason='not the guard')),
               'missing g2 record':mutate(idx_guard,lambda r:r['decision'].pop('g2')),
               'nn_pitch is not the pitch before G2H':mutate(idx_guard,lambda r:r['decision']['g2'].update(nn_pitch=(r['decision']['g2']['nn_pitch']+1)%len(r['pitch_table']))),
               'altitude differs from the own position':mutate(idx_guard,lambda r:r['decision']['g2'].update(altitude=r['decision']['g2']['altitude']+500.)),
               'guard differs from the l1 record':mutate(idx_guard,lambda r:r['decision']['g2'].update(guard='Nobody')),
               'reason differs':mutate(idx_other,lambda r:r['decision']['g2'].update(reason='no guard')),
               'guard row kept (hold missing)':mutate(idx_guard,lambda r:(r['decision']['g2'].update(applied=False,applied_pitch=r['decision']['g2']['nn_pitch'],command_deg=None,reason='guard altitude hold'),r['applied_action'].update(pitch=r['decision']['g2']['nn_pitch'])))}
        if idx_mws is not None:cases['hold under own MWS']=mutate(idx_mws,force)
        for label,rr in cases.items():
            assert rejects(rr,arm),(arm,label)
            vio[arm+': '+label]='rejected'
        # 土台の腕に g2 の記録・pitch の差し替えが混ざったら拒否
        base_arm='S3G' if family=='S3' else 'L1'
        assert rejects(rows,base_arm);vio[base_arm+': g2 records in the baseline']='rejected'
    checks['violations']=vio
    files={n:sha(HERE/'verify'/n) for n in sorted(p.name for p in (HERE/'verify').glob('*.py'))}
    for n in files:
        if n in ('g2_verify.py','l2_verify.py','s3_verify.py','l1_verify.py','g2_reference.py'):continue
        assert files[n]==sha(S3_EXPLORATION/'helpers'/n),n
    assert files['l1_verify.py']==sha(ROOT/'experiments/2026-11-26_l1-exploration/helpers/l1_verify.py') and files['g2_reference.py']==sha(HERE/'helpers/g2_reference.py')
    save(HERE/'verify_checks.json',dict(status='passed',checks=checks,files_sha256=files,
         unchanged_from_S3_exploration=sorted(n for n in files if n not in ('g2_verify.py','l2_verify.py','s3_verify.py','l1_verify.py','g2_reference.py')),
         changed=dict(l2_verify='switch_time argument (default 630.0)',s3_verify='switch_time argument passed to l2_verify (default 630.0)'),
         new=['g2_verify.py'],performance_samples_added=0))
    print(json.dumps({k:v for k,v in checks.items() if k!='overlay_applied_rows'},ensure_ascii=False))


if __name__=='__main__':main()
