"""LCR 実ZIP7のカード（R0〜LCの実ZIP7と同じ7条件）。監査・予約済みseed（lcr_seed_binding.json の actual_zip7、28376001〜007）だけを使う。
LCR の独立追試の最終判定（stage.PREVIOUS）と探索の判定（stage.EXPLORATION）が superior / noninferior のときだけ作る。"""
import json
from common import HERE,ROOT,read,sha
from stage import PREVIOUS,EXPLORATION
CONDITIONS=[('H4','Red'),('H4','Blue'),('BenchMark','Red'),('BenchMark','Blue'),('C0','Red'),('C0','Blue'),('self','Red')]
def cards(seeds):
    assert len(seeds)==7==len(set(seeds))
    return [dict(card_id=f'actual_ZIP_Z{i}_{o}_{c}_LCR_normal',phase='actual_ZIP',block='Z',seed_slot=f'Z{i}',opponent=o,color=c,variant='LCR',mode='normal',seed=s) for i,((o,c),s) in enumerate(zip(CONDITIONS,seeds))]
def plan():
    b=read(HERE/'lcr_seed_binding.json');assert b['status']=='audited_reserved' and sha(HERE/'lcr_seed_binding.json')==sha(ROOT/'experiments/2026-12-11_lcr-exploration/lcr_seed_binding.json')
    previous=read(ROOT/PREVIOUS['path']);assert previous[PREVIOUS['field']] in PREVIOUS['allowed'],previous[PREVIOUS['field']]
    explo=read(ROOT/EXPLORATION['path']);assert explo[EXPLORATION['field']] in EXPLORATION['allowed'],explo[EXPLORATION['field']]
    c=cards(b['reserved_ranges']['actual_zip7'])
    common=dict(phase='actual_ZIP',session_seconds=10800,all_raw_cap_bytes=62914560,output_cap_bytes=61865984,replay_seconds_each=600)
    jobs=[dict(id='actual_ZIP_0',index=0,requires=[],cards=c[:1],**common),dict(id='actual_ZIP_1',index=1,requires=['actual_ZIP_0'],cards=c[1:],**common)]
    return dict(status='prepared_LCR_actual_ZIP7',jobs=jobs,matches=7,max_parallel=5,max_retries=1,completion_status='LCR_actual_ZIP7_all_recovered_verified',
        lcr_seed_binding_SHA256=sha(HERE/'lcr_seed_binding.json'),actual_zip_SHA256=read(HERE/'actual_zip.json')['zip_sha256'],
        previous_gate=dict(path=PREVIOUS['path'],SHA256=sha(ROOT/PREVIOUS['path']),value=previous[PREVIOUS['field']]),
        exploration_gate=dict(path=EXPLORATION['path'],SHA256=sha(ROOT/EXPLORATION['path']),value=explo[EXPLORATION['field']]),
        criterion='analyze.py (design.md section 2, fixed before first POST)')
if __name__=='__main__':
    dest=HERE/'plan.json';assert not dest.exists();dest.write_text(json.dumps(plan(),ensure_ascii=False,indent=1)+'\n');print('plan written')
