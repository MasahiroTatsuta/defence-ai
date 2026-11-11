"""Read-only summaries of the learned gate from accepted CPU original observations.

Forward calls are dependent observations, not independent performance samples.
No simulator access, counterfactual score, parameter tuning, or causal labels.
"""
from pathlib import Path
from common import HERE,read,save,sha,stamp

def report():
    groups={};cases=[]
    for pin in sorted((HERE/'comparison_accepted').glob('*.json')):
        selected=read(pin);attempt=Path(selected['attempt']);job=read(attempt/'job.json')
        done=read(attempt/'recovery_done.json');assert done['inventory_sha256']==selected['inventory_sha256']
        arc=attempt/'job01/recovered';inventory=read(arc/'inventory.json')
        roots=list((arc/'files').rglob('evidence_inventory.json'));assert len(roots)==1;out=roots[0].parent
        for card in job['cards']:
            path=out/'matches'/card['card_id']/'metrics.json';relative=str(path.relative_to(arc));assert sha(path)==inventory[relative]['sha256']
            summary=read(path)['switch_context_summary'];used=False
            for condition,row in summary.items():
                if not condition.startswith('SubmissionAgent|'):continue
                used=True;key=job['phase']+'|'+condition
                total=groups.setdefault(key,dict(phase=job['phase'],condition=condition,calls=0,games=0,gate_sum=[0.,0.,0.],gate_argmax_counts=[0,0,0],mean_absolute_delta_sum=0.,max_absolute_delta=0.,head_absolute_delta_sum={},head_centered_absolute_delta_sum={},head_delta_range_max={}))
                assert row['calls']==row['observer_RNG_checks'] and row['max_absolute_delta']<=.5+1e-7
                total['calls']+=row['calls'];total['games']+=1
                for i in range(3):total['gate_sum'][i]+=row['gate_sum'][i];total['gate_argmax_counts'][i]+=row['gate_argmax_counts'][i]
                total['mean_absolute_delta_sum']+=row['mean_absolute_delta_sum'];total['max_absolute_delta']=max(total['max_absolute_delta'],row['max_absolute_delta'])
                for head,value in row['head_absolute_delta_sum'].items():total['head_absolute_delta_sum'][head]=total['head_absolute_delta_sum'].get(head,0.)+value
                for head,value in row['head_centered_absolute_delta_sum'].items():total['head_centered_absolute_delta_sum'][head]=total['head_centered_absolute_delta_sum'].get(head,0.)+value
                for head,value in row['head_delta_range_max'].items():total['head_delta_range_max'][head]=max(total['head_delta_range_max'].get(head,0.),value)
            if used:cases.append(dict(phase=job['phase'],card_id=card['card_id'],metrics_sha256=sha(path)))
    rows=[]
    for group in groups.values():
        n=group['calls'];assert n>0
        rows.append(dict(phase=group['phase'],condition=group['condition'],calls=n,games=group['games'],mean_gate=[v/n for v in group['gate_sum']],
                         dominant_expert_counts=group['gate_argmax_counts'],mean_absolute_logit_correction=group['mean_absolute_delta_sum']/n,
                         max_absolute_logit_correction=group['max_absolute_delta'],mean_absolute_correction_by_head={k:v/n for k,v in group['head_absolute_delta_sum'].items()},
                         centered_valid_bin_correction_by_head={k:v/n for k,v in group['head_centered_absolute_delta_sum'].items()},max_valid_bin_logit_range_by_head=group['head_delta_range_max']))
    result=dict(status='accepted_case_gate_diagnostics',at=stamp(),rows=rows,cases=cases,
                performance_samples_added=0,interpretation='dependent Agent observation frames; association only; enemy-missile observations need not target this aircraft')
    save(HERE/'switch_diagnostics.json',result)
    return result

if __name__=='__main__':report()
