"""仕組みの確認 (a)〜(d) の見込み：LCR の実記録（探索・追試の G の LCR の試合）で、HR(a) が当たった行のうち、引き金＋60秒以降の行が1行以上ある試合の割合など。
軌跡は LCR のまま（遅れで生き残る突破役の分は入らない）。"""
import glob,json,lzma,collections,sys
from pathlib import Path
E=Path('/Users/masahiro/dev/defence-ai/experiments')
out=collections.defaultdict(lambda:dict(n=0,applied_any=0,applied_after=0,delayed=0,hold_after=0,gated_n=0))
for d in ('2026-12-11_lcr-exploration','2026-12-12_lcr-confirmation'):
    for m in sorted(glob.glob(str(E/d/'runs/*/job01/recovered/files/*/matches/*_G_*_LCR_normal'))):
        opp=Path(m).name.split('_')[5];o=out[opp];o['n']+=1
        any_a=after=0;dl=0;ho=0
        with lzma.open(m+'/s1_legal.jsonl.xz','rt') as f:
            for line in f:
                r=json.loads(line);h=r['decision'].get('hr_hold');g=r['decision'].get('hr')
                if not h or not h.get('applied'):continue
                any_a=1
                if float(r['input']['t'])>=float(g['trigger_time'])+60.0:after=1;ho+=1
                else:dl+=1
        o['applied_any']+=any_a;o['applied_after']+=after;o['delayed']+=dl;o['hold_after']+=ho;o['gated_n']+=(dl+ho)>0
for k,v in sorted(out.items()):print(k,v)
h=[out[k] for k in ('HS3','HK2')];n=sum(x['n'] for x in h)
print('hunters: LCR gate rate %.3f, after-delay rate %.3f (n=%d)'%(sum(x['applied_any'] for x in h)/n,sum(x['applied_after'] for x in h)/n,n))
g=sum(x['gated_n'] for x in out.values());print('delay rows per gated match %.1f, hold rows per gated-after match %.1f'%(sum(x['delayed'] for x in out.values())/g,sum(x['hold_after'] for x in out.values())/max(1,sum(x['applied_after'] for x in out.values()))))
