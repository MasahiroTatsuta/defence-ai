"""ローカルstdlibのみ。残6戦の全原票と予定3対を独立再検査する。"""
from pathlib import Path
import sys
from build import read,sha

def audit_remaining(root,probe):
    root,probe=Path(root),Path(probe)
    plan=read(probe/'plan.json');binding=read(root/'binding.json');state=read(root/'state.json')
    cards=plan['cards'][2:];pairs=[cards[i:i+2] for i in (0,2,4)]
    if state['status']!='complete_pending_recovery_audit' or state['stage']!='remaining' or state['native_completed_matches']!=6 or state['failure'] is not None or state['completed_pairs']!=[g[0]['block_id'] for g in pairs]:raise ValueError('remaining native stage incomplete or wrong pairs')
    inventory=read(root/'inventory.json')
    if set(inventory)!={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p.name!='inventory.json'}:raise ValueError('native file set differs')
    for n,pin in inventory.items():
        if sha(root/n)!=pin['sha256'] or (root/n).stat().st_size!=pin['bytes']:raise ValueError('native output changed')
    if sha(root/'binding.json')!=sha(probe/'binding.json') or sha(root/'binding.json')!=plan['reward_binding_sha256'] or read(root/'plan.json')!=plan:raise ValueError('binding/plan differs')
    if {p.name for p in root.iterdir() if p.is_dir()}!={c['card_id'] for c in cards}:raise ValueError('missing/extra match directory')
    for card in cards:
        if read(root/card['card_id']/'card.json')!=card:raise ValueError('actual card differs from planned card')
    binding['_file_sha256']=sha(root/'binding.json')
    sys.path.insert(0,str(probe))
    try:
        from verify_neutrality import verify_pair
        reports={g[0]['block_id']:verify_pair(*(root/c['card_id'] for c in g),probe/'runtime',binding) for g in pairs}
    finally:sys.path.remove(str(probe))
    return dict(status='passed',role='recovered_remaining_three_pairs_audit',verified_matches=6,verified_pairs=3,
        binding_sha256=binding['_file_sha256'],raw_inventory_sha256=sha(root/'inventory.json'),raw_files_checked=len(inventory),pairs=reports,
        kaggle_saved_version_metadata_verified=False,performance_samples_added=0)
