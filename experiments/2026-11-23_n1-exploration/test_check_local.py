"""Notebook内の検査（helpers/s1_check.py → n1_verify.check_match → w1_verify.check_match(·,'D2')）を、D2探索で実際に記録されたD2の試合（Gブロック）で手元実行する。
(1) D2の記録をそのまま土台D2として検査 → 合格（N1の記録0、pitchはNNのまま、deployが使ったpitchも一致）
(2) 同じ記録をN1の形へ変換（各行の合法入力に n1_reference.decide を当て、高度保持の行は pitch を差し替え、deployが使うpitch（last_action_obs[1]）もその値にする）→ 合格、n1_applied が一致
(3) 違反：N1の記録をD2として検査・突破役のpitchを変えた・自機MWS中にpitchを変えた・記録の高度の改変・deployが使ったpitchが古いまま・目標高度12kmで作った記録 → 不合格
あわせて、D2の実記録にN1の規則を当てたときの高度保持の行数（N1の1試合あたりの見込み）を数える。性能やnative互換性の証拠ではない。"""
import hashlib,json,lzma,shutil,sys,tempfile
from pathlib import Path
from common import HERE,ROOT,read
sys.path.insert(0,str(HERE/'helpers'))
import n1_reference as n1
from s1_check import verify
D2E=ROOT/'experiments/2026-11-21_d2-exploration'


def rows(path):
    with lzma.open(path,'rt') as f:return [json.loads(l) for l in f]


def write_stream(dest,data):
    raw=b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in data)
    with lzma.open(dest/'s1_legal.jsonl.xz','wb') as f:f.write(raw)
    m=read(dest/'s1_probe_manifest.json');h=hashlib.sha256()
    for line in raw.splitlines(keepends=True):h.update(line)
    m['stream'].update(uncompressed_sha256=h.hexdigest(),uncompressed_bytes=len(raw),rows=len(data))
    (dest/'s1_probe_manifest.json').write_text(json.dumps(m))


def convert(data,hold=None):
    """各行を、N1の高度保持（目標高度 hold、既定は n1.HOLD_ALTITUDE_M）で作り直す。turn・target はD2の記録のまま。"""
    out=[];applied=0;old=n1.HOLD_ALTITUDE_M
    if hold is not None:n1.HOLD_ALTITUDE_M=hold
    try:
        for r in data:
            r=json.loads(json.dumps(r));nn=r['nn_action'];s=r['input'];d=r['decision']
            me=next(f for f in s['friends'] if f['name']==s['own']);alt=-float(me['p'][2])
            got=n1.decide(s['own'],nn['pitch'],d.get('strikers'),s['own_mws'],alt,r['pitch_table'])
            d['n1']=dict(got,nn_pitch=nn['pitch'],altitude=alt);r['applied_action']['pitch']=got['applied_pitch']
            r['last_action_obs'][1]=r['pitch_table'][got['applied_pitch']];applied+=got['applied'];out.append(r)
    finally:n1.HOLD_ALTITUDE_M=old
    return out,applied


def expect_violation(tmp,data,variant='N1'):
    (tmp/'card.json').write_text(json.dumps(dict(read(tmp/'card.json'),variant=variant)));write_stream(tmp,data)
    try:verify(tmp)
    except AssertionError:return True
    return False


def main():
    plan=read(D2E/'plan.json');cards=[];per=[]
    for job in plan['jobs'][:3]:
        acc=read(D2E/'accepted'/(job['id']+'.json'));root=Path(acc['output_root']);root=root if root.is_absolute() else D2E/root
        for c in acc['checks']:
            if c['card']['block']=='G' and c['card']['variant']=='D2':cards.append((c['card'],root/'matches'/c['card']['card_id']))
    for card,src in cards:per.append(convert(rows(src/'s1_legal.jsonl.xz'))[1])
    card,src=cards[0]
    tmp=Path(tempfile.mkdtemp())/'m';shutil.copytree(src,tmp)
    a=verify(tmp);assert a['status']=='passed' and a['rules']['n1_records']==0 and a['rules']['w1_records']==a['records'] and a['max_pitch_applied_error']<5e-7
    data,n=convert(rows(tmp/'s1_legal.jsonl.xz'));assert n>0
    (tmp/'card.json').write_text(json.dumps(dict(card,variant='N1')));write_stream(tmp,data)
    b=verify(tmp);assert b['status']=='passed' and b['rules']['n1_applied']==n and b['rules']['n1_records']==b['records'] and b['rules']['n1_boundary']==0 and b['rules']['n1_invalid']==0,b['rules']
    assert b['rules']['dual_extra']==a['rules']['dual_extra'] and b['rules']['held']==a['rules']['held']
    checks={}
    checks['N1_records_checked_as_D2']=expect_violation(tmp,data,'D2')
    def mutate(fn):
        bad=json.loads(json.dumps(data));fn(bad);return expect_violation(tmp,bad)
    def striker(bad):
        r=next(r for r in bad if r['decision']['strikers'] and r['input']['own'] in r['decision']['strikers'] and not r['input']['own_mws'])
        k=(r['applied_action']['pitch']+1)%9;r['applied_action']['pitch']=k;r['decision']['n1'].update(applied=True,applied_pitch=k,reason='altitude_hold');r['last_action_obs'][1]=r['pitch_table'][k]
    def under_mws(bad):
        r=next(r for r in bad if r['input']['own_mws'] and r['decision']['strikers'] and r['input']['own'] not in r['decision']['strikers'])
        k=(r['applied_action']['pitch']+1)%9;r['applied_action']['pitch']=k;r['decision']['n1'].update(applied=True,applied_pitch=k,reason='altitude_hold');r['last_action_obs'][1]=r['pitch_table'][k]
    def altitude(bad):
        r=next(r for r in bad if r['decision']['n1']['applied']);r['decision']['n1']['altitude']+=1.0
    def stale(bad):
        r=next(r for r in bad if r['decision']['n1']['applied'] and r['decision']['n1']['applied_pitch']!=r['nn_action']['pitch']);r['last_action_obs'][1]=r['pitch_table'][r['nn_action']['pitch']]
    for name,fn in (('striker_pitch_changed',striker),('pitch_changed_under_own_MWS',under_mws),('recorded_altitude_altered',altitude),('deploy_pitch_stale',stale)):checks[name]=mutate(fn)
    h12,_=convert(rows(src/'s1_legal.jsonl.xz'),12000.)
    checks['hold_12km_record']=expect_violation(tmp,h12)
    write_stream(tmp,data);(tmp/'card.json').write_text(json.dumps(dict(card,variant='N1')))
    assert all(v is True for v in checks.values()),checks
    print(dict(status='passed',source_match=card['card_id'],rows=a['records'],D2_baseline={k:a['rules'][k] for k in ('n1_records','dual_extra','held','support_alt_300s_median')},
               converted={k:b['rules'][k] for k in ('n1_records','n1_applied','n1_changed','n1_striker','n1_own_mws','n1_boundary','support_alt_300s_median')},violations_rejected=checks,
               counterfactual_hold_rows_per_D2_match=dict(matches=len(per),mean=sum(per)/len(per),min=min(per),max=max(per))))


if __name__=='__main__':main()
