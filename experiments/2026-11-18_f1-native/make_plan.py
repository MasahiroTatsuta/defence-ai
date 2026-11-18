"""F1 native10のカード（experiments/2026-11-18_f1-design/design.md 3-2）。監査・予約済みのnative seed 1個だけを使う。
F1×{B26, A25, S1a}×{赤, 青}＝6戦と、基準 S1a×{B26, A25}×{赤, 青}＝4戦。先頭1戦（F1×相手S1a×赤）の全回収・検査のあと残り9戦。"""
import json
from common import HERE,read,sha


def cards(seed):
    combos=[('F1',o,c) for o in ('B26','A25','S1a') for c in ('Red','Blue')]+[('S1a',o,c) for o in ('B26','A25') for c in ('Red','Blue')]
    head=('F1','S1a','Red');combos.remove(head);combos=[head]+combos
    assert len(combos)==10==len(set(combos))
    return [dict(card_id=f'native_N{i:02d}_{o}_{c}_{v}_normal',phase='native',seed_slot='N0',opponent=o,color=c,variant=v,mode='normal',seed=seed) for i,(v,o,c) in enumerate(combos)]


def plan():
    b=read(HERE/'f1_seed_binding.json');assert b['status']=='audited_reserved';seed,=b['reserved_ranges']['native'];c=cards(seed)
    common=dict(phase='native',session_seconds=10800,all_raw_cap_bytes=62914560,output_cap_bytes=61865984,replay_seconds_each=600)
    jobs=[dict(id='native_0',requires=[],cards=c[:1],**common),dict(id='native_1',requires=['native_0'],cards=c[1:],**common)]
    return dict(status='prepared_F1_native10',jobs=jobs,matches=10,max_parallel=1,max_retries=1,completion_status='F1_native10_all_recovered_verified',
        f1_seed_binding_SHA256=sha(HERE/'f1_seed_binding.json'),performance_samples_added=0,criterion='analyze.py (experiments/2026-11-18_f1-design/design.md section 3-2, fixed before first POST)',
        purpose='F1の実simulator疎通と規則の確認（取り消しが条件どおりにだけ起き、実際に働くこと）。性能判定には使わない')


if __name__=='__main__':
    dest=HERE/'plan.json';assert not dest.exists();dest.write_text(json.dumps(plan(),ensure_ascii=False,indent=1)+'\n');print('plan written')
