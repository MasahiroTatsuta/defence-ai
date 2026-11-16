"""S2 native18のカード（design.md 3-2）。監査・予約済みのnative seed 1個だけを使う。先頭1戦（S2b×相手S1a×赤）の全回収・検査のあと残り17戦。"""
import json
from common import HERE,read,sha
ARMS=('S2a','S2b','S2c','S2d')
def cards(seed):
    combos=[(v,o,c) for v in ARMS for o in ('B26','S1a') for c in ('Red','Blue')]+[('S1a','B26',c) for c in ('Red','Blue')]
    head=('S2b','S1a','Red');combos.remove(head);combos=[head]+combos
    assert len(combos)==18==len(set(combos))
    return [dict(card_id=f'native_N{i:02d}_{o}_{c}_{v}_normal',phase='native',seed_slot='N0',opponent=o,color=c,variant=v,mode='normal',seed=seed) for i,(v,o,c) in enumerate(combos)]
def plan():
    b=read(HERE/'s2_seed_binding.json');assert b['status']=='audited_reserved';seed,=b['reserved_ranges']['native'];c=cards(seed)
    common=dict(phase='native',session_seconds=10800,all_raw_cap_bytes=62914560,output_cap_bytes=61865984,replay_seconds_each=600)
    jobs=[dict(id='native_0',requires=[],cards=c[:1],**common),dict(id='native_1',requires=['native_0'],cards=c[1:],**common)]
    return dict(status='prepared_S2_native18',jobs=jobs,matches=18,max_parallel=1,max_retries=1,completion_status='S2_native18_all_recovered_verified',
        s2_seed_binding_SHA256=sha(HERE/'s2_seed_binding.json'),performance_samples_added=0,criterion='analyze.py (design.md section 3-2, fixed before first POST)',
        purpose='S2の実simulator疎通と前提の確認（高度・速度・発射距離）。性能判定には使わない')
if __name__=='__main__':
    dest=HERE/'plan.json';assert not dest.exists();dest.write_text(json.dumps(plan(),ensure_ascii=False,indent=1)+'\n');print('plan written')
