"""T1探索の verify_case（verify.py）を、Kaggleの実記録で確かめる（Hostのみ、新しい対戦0）。stdlibのみ。出力 check_test.json（local_checks.json が参照する）。
(1) NNの相手：G2独立追試の G2H の実記録（相手 HS3・HK2・B26・A25 から各1試合）。
    G2の外部trace（s1_probe）は T1 の旗の名前を持たないので、写しの s1_probe_manifest.json の arm_flags にだけ STRIKER_THREAT_DESCENT=None を足す（G2Hの値と同じ）。
    相手のbytes（opponent_binding.json）・相手の設定・NNの数（2）・NN行動の再生・規則の全行再計算（g2_verify）が通る。
(2) BMR：V3の実記録（G2H・T1 × BMR、各2試合）。V3は opponent_binding.json を残していないので、写しへ凍結したBMRのmemberを書く。
    相手の設定（配布BenchMarkの Random）・NNの数（1）・T1の規則の全行再計算（t1_verify）が通り、T1が当たった行が0より多い。
(3) 拒否：相手のbytesの食い違い、相手の取り違え（BMRの記録を HS3 として）、腕の取り違え（G2Hの記録を T1、T1の記録を G2H として）、
    BMRの設定の食い違い（NNの相手の記録を BMR として）。"""
import json,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import verify
from common import read,save,sha
SCRATCH=Path('/private/tmp/claude-501/s/948434886420/scratchpad/t1e_check_test')


def roots(run):
    out=[]
    for f in sorted((ROOT/run/'accepted').glob('*.json')):
        out.append(Path(read(f)['output_root'])/'matches')
    return out


def find(run,pred,limit):
    got=[]
    for r in roots(run):
        for m in sorted(r.iterdir()):
            c=read(m/'card.json')
            if pred(c):got.append(m)
            if len(got)>=limit:return got
    raise AssertionError((run,len(got)))


def copy(src,name):
    d=SCRATCH/name
    if d.exists():shutil.rmtree(d)
    shutil.copytree(src,d)
    return d


def add_t1_flag(d):
    m=read(d/'s1_probe_manifest.json')
    for v in m['modules'].values():
        assert 'STRIKER_THREAT_DESCENT' not in v['arm_flags'];v['arm_flags']['STRIKER_THREAT_DESCENT']=None
    (d/'s1_probe_manifest.json').write_text(json.dumps(m))


def set_card(d,**kw):
    c=read(d/'card.json');c.update(kw);(d/'card.json').write_text(json.dumps(c));return c


def rejected(d,card,fixed):
    try:verify.verify_case(d,card,fixed);return False
    except (AssertionError,KeyError,ValueError,TypeError):return True


def main():
    fixed=read(HERE/'source_manifest.json');bmr_pins=read(HERE/'t1_opponents.json')['members_sha256']['BMR']
    out=dict(nn_opponents=[],bmr=[],rejections={})
    # (1) NNの相手：G2追試の G2H（相手ごとに1試合）
    for o in ('HS3','HK2','B26','A25'):
        m,=find('experiments/2026-12-04_g2-confirmation',lambda c,o=o:c['variant']=='G2H' and c['opponent']==o and c['block']=='G',1)
        d=copy(m,'nn_'+o);add_t1_flag(d);card=read(d/'card.json')
        c,p,size,sec=verify.verify_case(d,card,fixed)
        out['nn_opponents'].append(dict(case=m.name,records=p['records'],g2_applied=p['rules']['g2_applied'],bytes=size))
    # (2) BMR：V3の G2H・T1
    for arm in ('G2H','T1'):
        for m in find('experiments/2026-12-05_v3-screen',lambda c,arm=arm:c['variant']==arm and c['opponent']=='BMR',2):
            d=copy(m,'bmr_'+m.name);(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='BMR',members_sha256=bmr_pins)))
            card=read(d/'card.json');c,p,size,sec=verify.verify_case(d,card,fixed)
            t1=p['rules'].get('t1_applied')
            if arm=='T1':assert t1>0,t1
            else:assert t1 is None
            out['bmr'].append(dict(case=m.name,arm=arm,records=p['records'],t1_applied=t1,bytes=size))
    # (3) 拒否
    d=SCRATCH/'nn_HS3';card=read(d/'card.json');good=read(d/'opponent_binding.json')
    bad=dict(good,members_sha256=dict(good['members_sha256'],**{'model.pth':'0'*64}));(d/'opponent_binding.json').write_text(json.dumps(bad))
    out['rejections']['opponent bytes mismatch']=rejected(d,card,fixed);(d/'opponent_binding.json').write_text(json.dumps(good))
    assert verify.verify_case(d,card,fixed)  # 元に戻せば通る
    t1case=next(SCRATCH/('bmr_'+x['case']) for x in out['bmr'] if x['arm']=='T1');g2case=next(SCRATCH/('bmr_'+x['case']) for x in out['bmr'] if x['arm']=='G2H')
    c=set_card(t1case,opponent='HS3');out['rejections']['BMR record labelled HS3']=rejected(t1case,c,fixed);c=set_card(t1case,opponent='BMR')
    c=set_card(g2case,variant='T1');out['rejections']['G2H record labelled T1']=rejected(g2case,c,fixed);set_card(g2case,variant='G2H')
    c=set_card(t1case,variant='G2H');out['rejections']['T1 record labelled G2H']=rejected(t1case,c,fixed);set_card(t1case,variant='T1')
    d=SCRATCH/'nn_B26';(d/'opponent_binding.json').write_text(json.dumps(dict(opponent='BMR',members_sha256=bmr_pins)))
    c=set_card(d,opponent='BMR');out['rejections']['NN opponent record labelled BMR']=rejected(d,c,fixed)
    assert all(out['rejections'].values()),out['rejections']
    out['status']='passed';out['note']='G2の実記録は外部traceが T1 の旗の名前を持たないため、写しの arm_flags にだけ STRIKER_THREAT_DESCENT=None を足した。V3の実記録は opponent_binding.json が無いため、写しへ凍結したBMRのmemberを書いた。'
    save(HERE/'check_test.json',out);print(json.dumps(dict(status='passed',nn=len(out['nn_opponents']),bmr=len(out['bmr']),rejections=len(out['rejections']))))

if __name__=='__main__':main()
