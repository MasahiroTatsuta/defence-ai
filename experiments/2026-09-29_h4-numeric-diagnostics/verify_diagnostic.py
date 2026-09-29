"""異常非再現を完治/性能改善と取り違えず、到達範囲と保存重みを検査。"""
import json
from pathlib import Path
import sys
import torch
from verify_checkpoint import verify
from prepare_training import WEIGHT_SHA
import hashlib

def main(out):
    dest=out/'diagnostic_check.json'
    try:
        assert not (out/'numeric_diagnostics/failure.json').exists()
        log=(out/'training.log').read_text();assert 'Learner finished server' in log
        check=verify(out)
        assert hashlib.sha256((out/'Learner-50.pth').read_bytes()).hexdigest()==WEIGHT_SHA
        initial=torch.load(out/'Learner-50.pth',map_location='cpu',weights_only=True)
        zero,=out.glob('training/*/policies/weight_pool/Learner-0.pth');actual=torch.load(zero,map_location='cpu',weights_only=True)
        assert set(actual)==set(initial) and all(torch.equal(actual[k],initial[k]) for k in initial)
        final=torch.load(out/check['checkpoint'],map_location='cpu',weights_only=True)
        assert set(final)==set(initial) and any(not torch.equal(final[k],initial[k]) for k in initial)
        audits=[json.loads(p.read_text()) for p in (out/'episode_audit').glob('*.json')]
        assert len(audits)==check['generated_matches']
        assert all(a['h4_excluded_from_learning'] and a['trainable_players']==4 and a['policy_map'].count('Learner')==4 for a in audits)
        assert sorted(a['match_info']['comparison']['index'] for a in audits)==list(range(len(audits)))
        for a in audits:
            c=a['match_info'];i=c['comparison']['index'];assert c['comparison']==dict(index=i,seed=26092810+i,mode='h4_half')
            own='Blue' if i%2==0 else 'Red';enemy='Red' if own=='Blue' else 'Blue'
            assert c['teams'][own]['Policy']=='Learner' and c['teams'][own]['Weight']==-1
            assert (c['teams'][enemy]['Policy']=='H4')==(i%4<2)
        registrations=[json.loads(p.read_text()) for p in (out/'process_initialization').glob('*.json')]
        assert len(registrations)==3 and all(r['h4_registered'] and r['episode_audit_installed'] for r in registrations)
        assert (out/'numeric_diagnostics/progress.json').exists()
        assert any((out/'ray_logs').glob('worker-*.err'))
        target=check['optimizer_updates']>=20000
        assert ('Diagnostic update target reached.' in log) if target else ('Time limit reached.' in log)
        check.update(status='completed_without_reproduction' if target else 'diagnostic_budget_exhausted',
                     target_updates=20000,target_epochs=None,reached_target=target,reached_update_target=target,initial_weight_verified=True,
                     changed_from_initial=True,audited_episodes=len(audits),registered_processes=len(registrations),
                     note='診断中に異常非再現。原因解消/同時間性能比較の成功を意味しない。')
    except Exception as exc:
        dest.write_text(json.dumps(dict(status='failed',reason=str(exc)),ensure_ascii=False));raise
    dest.write_text(json.dumps(check,ensure_ascii=False,indent=2,allow_nan=False));print(json.dumps(check,ensure_ascii=False))

if __name__=='__main__':main(Path(sys.argv[1]))
