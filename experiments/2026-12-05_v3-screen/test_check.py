"""V3 の s1_check（helpers/s1_check.py）の検査（Hostのみ、新しい対戦0）。stdlibのみ。出力 check_test.json（local_checks.json が参照する）。
(1) L2の実記録（L2探索の試合dir）：V3の s1_check が通り、保存した s1_check.json（Kaggle側で当時の s1_check が書いたもの）と共通の鍵で一致する（浮動小数の誤差は verify.py と同じ許容）。
(2) G2Hの実記録（G2追試の試合dir）：同上。
(3) T1：G2Hの実記録の試合dirへ、T1をこの検査の中で当てはめた合成dir（s1_legal の行、deployが使ったpitch〈last_action_obs[1]〉、manifestのSHA、カードの腕）：通り、
    T1の行の数が当てはめの数と一致し、G2Hの部分の集計が(2)と同じ。
(4) L1H：V2のL1の実記録の試合dirへ、守り役の高度保持（独立に書いた規則、L1系統）を当てはめた合成dir：通る。
(5) 腕の取り違え（L2の記録を'G2H'、G2Hの記録を'T1'・'L2'、T1の合成を'G2H'、L1Hの合成を'L2'・'T1'として検査）を拒否する。
(6) verify.py の腕ごとの確認（rule_checks：全規則が全行で評価され例外0）が、(1)〜(4)の4腕すべてで通る。"""
import copy,hashlib,json,lzma,math,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE/'helpers'))
import s1_check
import verify
import t1_reference as t1
from s1_reference import is_escort_track
SCRATCH=Path('/private/tmp/claude-501/s/948434886420/scratchpad/v3_check_test')
FILES=('card.json','s1_probe_manifest.json','s1_legal.jsonl.xz','calls.jsonl.xz')


def matches(run,variant,limit,opponents=None):
    out=[]
    for m in sorted((ROOT/run).glob('runs/*/job01/recovered/files/*/matches/*')):
        card=json.loads((m/'card.json').read_text())
        if opponents is not None and card['opponent'] not in opponents:continue
        if card['variant']==variant and (m/'s1_legal.jsonl.xz').exists() and (m/'s1_check.json').exists() or (card['variant']==variant and variant=='L1' and (m/'s1_legal.jsonl.xz').exists()):out.append(m)
        if len(out)>=limit:break
    assert len(out)==limit,(run,variant,len(out))
    return out


def same_report(host,saved):
    common=set(host)&set(saved);assert {'rules','records','max_body_conversion_error','max_actual_last_action_error'}<=common
    for key in common:
        if key in ('max_body_conversion_error','max_actual_last_action_error'):
            gap=2e-12+1e-14 if key=='max_body_conversion_error' else 1e-14
            assert abs(host[key]-saved[key])<=gap,(key,host[key],saved[key])
        else:assert host[key]==saved[key],key
    return sorted(set(host)^set(saved))


def rows_of(d):return [json.loads(l) for l in lzma.open(d/'s1_legal.jsonl.xz','rt')]


def synthetic(src,name,variant,rows):
    """試合dirの写しを作り、s1_legal の行を書き換え、manifest の stream のSHA・bytesとカードの腕を合わせる"""
    d=SCRATCH/name
    if d.exists():shutil.rmtree(d)
    d.mkdir(parents=True)
    for f in FILES:shutil.copy2(src/f,d/f)
    data=b''.join((json.dumps(r,separators=(',',':'),allow_nan=False)+'\n').encode() for r in rows)
    with lzma.open(d/'s1_legal.jsonl.xz','wb') as f:f.write(data)
    m=json.loads((d/'s1_probe_manifest.json').read_text());m['stream']=dict(m['stream'],uncompressed_sha256=hashlib.sha256(data).hexdigest(),uncompressed_bytes=len(data))
    assert m['records']==len(rows);(d/'s1_probe_manifest.json').write_text(json.dumps(m))
    c=json.loads((d/'card.json').read_text());c['variant']=variant;(d/'card.json').write_text(json.dumps(c))
    return d


def own_p(r):
    me=[f for f in r['input']['friends'] if f['name']==r['input']['own']];assert len(me)==1;return tuple(float(x) for x in me[0]['p'])


def apply_t1(rows):
    out=[];n=0
    for r in rows:
        r=copy.deepcopy(r);d=r['decision'];s3=d['s3'];g2=d['g2']
        rec=t1.decide(s3.get('applied') is True,s3['applied_pitch'],own_p(r),[(tuple(p),tuple(v)) for p,v in r['input']['enemies']],is_escort_track,r['pitch_table'])
        d['t1']=dict(rec,s3_pitch=s3['applied_pitch'])
        if rec['applied']:
            assert g2.get('applied') is not True;n+=1
            g2['nn_pitch']=g2['applied_pitch']=rec['applied_pitch'];r['applied_action']['pitch']=rec['applied_pitch']
            r['last_action_obs'][1]=r['pitch_table'][rec['applied_pitch']]
        out.append(r)
    return out,n


def independent_guard_command(alt):
    e=12000.-alt
    return 10. if e>1500. else 5. if e>250. else 0. if e>=-250. else -5. if e>=-1500. else -10.


def apply_guard_hold(rows):
    """L1の実記録へ守り役の高度保持（L1系統：G2Hの前の pitch はNNの値）を重ねる（experiments/2026-12-03_g2-source/test_verify.py の overlay と同じ規則を独立に書いたもの）"""
    out=[];n=0
    for r in rows:
        r=copy.deepcopy(r);inp=r['input'];d=r['decision'];own=inp['own'];before=r['nn_action']['pitch'];alt=-own_p(r)[2]
        l1=d.get('l1');guard=None if l1 is None or str(l1.get('reason')).startswith('invalid') else l1.get('guard')
        rec=dict(applied=False,nn_pitch=before,applied_pitch=before,guard=guard,altitude=alt,command_deg=None,reason=None)
        if guard is None:rec['reason']='no guard'
        elif guard!=own:rec['reason']='not the guard'
        elif inp.get('own_mws') is None:rec['reason']='unknown own MWS'
        elif inp['own_mws']:rec['reason']='own MWS'
        else:
            c=independent_guard_command(alt);hits=[i for i,v in enumerate(r['pitch_table']) if abs(v-math.radians(c))<=1e-9];assert len(hits)==1
            rec.update(applied=True,applied_pitch=hits[0],command_deg=c,reason='guard altitude hold');n+=1
            r['last_action_obs'][1]=r['pitch_table'][hits[0]]
        r['applied_action']=dict(r['applied_action'],pitch=rec['applied_pitch']);d['g2']=rec
        out.append(r)
    return out,n


def rejected(d,variant):
    c=json.loads((d/'card.json').read_text());orig=c['variant'];c['variant']=variant;(d/'card.json').write_text(json.dumps(c))
    try:
        s1_check.verify(d);ok=False
    except (AssertionError,ValueError,KeyError,TypeError) as e:ok=True;msg=type(e).__name__+': '+str(e)[:120]
    finally:
        c['variant']=orig;(d/'card.json').write_text(json.dumps(c))
    assert ok,('mixed-up arm accepted',d.name,variant)
    return msg


def main():
    out=dict(L2_real=[],G2H_real=[],T1_synthetic=[],L1H_synthetic=[],mixups={})
    l2=matches('experiments/2026-11-27_l2-exploration','L2',4)
    for m in l2:
        h=s1_check.verify(m);diff=same_report(h,json.loads((m/'s1_check.json').read_text()));verify.rule_checks('L2',h)
        out['L2_real'].append(dict(case=m.name,records=h['records'],l1_applied=h['rules']['l1_applied'],keys_only_in_one=diff))
    g2h=matches('experiments/2026-12-04_g2-confirmation','G2H',4,('HS3','HK2'));g2rules={}   # T1が当たる相手（対A25は1試合1.4行で0の試合がある）
    for m in g2h:
        h=s1_check.verify(m);diff=same_report(h,json.loads((m/'s1_check.json').read_text()));g2rules[m.name]=h['rules'];verify.rule_checks('G2H',h)
        out['G2H_real'].append(dict(case=m.name,records=h['records'],g2_applied=h['rules']['g2_applied'],keys_only_in_one=diff))
        rows,n=apply_t1(rows_of(m));d=synthetic(m,'T1_'+m.name,'T1',rows);ht=s1_check.verify(d);verify.rule_checks('T1',ht)
        assert ht['rules']['t1_applied']==n and ht['rules']['t1_invalid']==ht['rules']['t1_boundary']==0
        assert {k:ht['rules'][k] for k in g2rules[m.name]}==g2rules[m.name]
        out['T1_synthetic'].append(dict(case=m.name,t1_applied=n,t1_changed=ht['rules']['t1_changed'],max_pitch_applied_error=ht['max_pitch_applied_error']))
        if not out['mixups']:
            out['mixups']['G2H real as T1']=rejected(m,'T1');out['mixups']['G2H real as L2']=rejected(m,'L2');out['mixups']['T1 synthetic as G2H']=rejected(d,'G2H')
    l1=matches('experiments/2026-12-03_v2-screen','L1',3)
    for m in l1:
        rows,n=apply_guard_hold(rows_of(m));d=synthetic(m,'L1H_'+m.name,'L1H',rows);h=s1_check.verify(d);verify.rule_checks('L1H',h)
        assert h['rules']['g2_applied']==n and h['rules']['g2_invalid']==h['rules']['g2_boundary']==0
        out['L1H_synthetic'].append(dict(case=m.name,g2_applied=n))
        if 'L1H synthetic as L2' not in out['mixups']:
            out['mixups']['L1H synthetic as L2']=rejected(d,'L2');out['mixups']['L1H synthetic as T1']=rejected(d,'T1')
    out['mixups']['L2 real as G2H']=rejected(l2[0],'G2H')
    assert all(x['t1_applied']>0 for x in out['T1_synthetic']) and all(x['g2_applied']>0 for x in out['L1H_synthetic'])
    out['rule_checks_all_four_arms']=True
    out['status']='passed';out['performance_claimed']=False
    (HERE/'check_test.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n');print(json.dumps(out,ensure_ascii=False)[:2500])


if __name__=='__main__':main()
