"""実ZIP7のカード（R0の実ZIP7と同じ7条件）。監査・予約済みseedだけを使う。"""
import json
from common import HERE,read,sha
CONDITIONS=[('H4','Red'),('H4','Blue'),('BenchMark','Red'),('BenchMark','Blue'),('C0','Red'),('C0','Blue'),('self','Red')]
def cards(seeds):
    assert len(seeds)==7==len(set(seeds))
    return [dict(card_id=f'actual_ZIP_Z{i}_{o}_{c}_S1a_normal',phase='actual_ZIP',seed_slot=f'Z{i}',opponent=o,color=c,variant='S1a',mode='normal',seed=s) for i,((o,c),s) in enumerate(zip(CONDITIONS,seeds))]
def plan():
    b=read(HERE/'zip7_seed_binding.json');assert b['status']=='audited_reserved';c=cards(b['reserved_ranges']['actual_ZIP'])
    common=dict(phase='actual_ZIP',session_seconds=10800,all_raw_cap_bytes=62914560,output_cap_bytes=61865984,replay_seconds_each=600)
    jobs=[dict(id='actual_ZIP_0',requires=[],cards=c[:1],**common),dict(id='actual_ZIP_1',requires=['actual_ZIP_0'],cards=c[1:],**common)]
    return dict(status='prepared_S1a_actual_ZIP7',jobs=jobs,matches=7,max_parallel=5,max_retries=1,completion_status='S1a_actual_ZIP7_all_recovered_verified',
        zip7_seed_binding_SHA256=sha(HERE/'zip7_seed_binding.json'),actual_zip_SHA256=read(HERE/'actual_zip.json')['zip_sha256'],
        confirmation_gate='experiments/2026-11-15_s1-confirmation/analysis.json (verdict A)',criterion='analyze.py (design.md section 2, fixed before first POST)')
if __name__=='__main__':
    assert read(HERE.parent/'2026-11-15_s1-confirmation/analysis.json')['verdict']=='A_S1a_both_colors_to_real_ZIP7'
    dest=HERE/'plan.json';assert not dest.exists();dest.write_text(json.dumps(plan(),ensure_ascii=False,indent=1)+'\n');print('plan written')
