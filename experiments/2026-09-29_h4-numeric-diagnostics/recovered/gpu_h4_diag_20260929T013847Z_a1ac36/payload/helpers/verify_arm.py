"""Kaggle専用。3時間の正常終了、固定初期値、全対戦カードと学習除外を検査。"""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
from prepare_pair import ARMS,SECONDS,SEED


def check_records(out,report):
    mode=ARMS[out.name]
    log=(out/'training.log').read_text()
    elapsed=[float(x) for x in re.findall(r'elapsedTime ([0-9.]+) sec\.',log)]
    assert elapsed and 'Time limit reached.' in log and 'Learner finished server' in log
    duration=max(elapsed)
    assert SECONDS<=duration<=SECONDS+900,('training duration outside budget',duration)
    assert report['epoch']>=3 and report['optimizer_updates']>0 and report['generated_matches']>14
    fatal=r'Traceback \(most recent call last\)|ActorDiedError|RayTaskError|CUDA out of memory|RuntimeError:|std::exception'
    for p in [out/'training.log',*(out/'ray_logs').glob('worker-*')]:assert not re.search(fatal,p.read_text()),p.name
    audits=[json.loads(p.read_text()) for p in (out/'episode_audit').glob('*.json')]
    rows=[]
    for p in out.glob('training/*/matches/matches*.csv'):
        with p.open() as f:rows.extend(csv.DictReader(f))
    assert len(rows)==len(audits)==report['generated_matches']
    assert sorted(int(r['Episode']) for r in rows)==list(range(1,len(rows)+1))
    assert sorted(a['match_info']['comparison']['index'] for a in audits)==list(range(len(audits)))
    counts=Counter();sides=Counter();audit_keys=Counter()
    for a in audits:
        assert a['h4_excluded_from_learning'] and a['trainable_players']==4 and a['steps']>0
        assert a['policy_map'].count('Learner')==4
        card=a['match_info'];tag=card['comparison'];i=tag['index']
        assert tag['mode']==mode and tag['seed']==SEED+i
        own='Blue' if i%2==0 else 'Red';enemy='Red' if own=='Blue' else 'Blue'
        teams=card['teams'];assert teams[own]['Policy']=='Learner' and teams[own]['Weight']==-1 and teams[own]['Suffix']==''
        op=teams[enemy];assert op['Policy'] in ('H4','Initial','Learner')
        expected_h4=mode=='h4_half' and i%4<2
        assert (op['Policy']=='H4')==expected_h4
        if op['Policy']=='Learner':assert op['Weight']>=0 and op['Suffix']=='_Past_'+enemy
        else:assert op['Weight']==-1 and op['Suffix']==''
        counts[op['Policy']]+=1;sides[own]+=1
        audit_keys[(teams['Blue']['Policy'],teams['Red']['Policy'],a['steps'])]+=1
    def label(text):
        return next(name for name in ('Learner','Initial','H4') if text.startswith(name))
    assert audit_keys==Counter((label(r['Blue']),label(r['Red']),int(r['numSteps'])) for r in rows)
    assert counts['Initial']>0 and counts['Learner']>0 and abs(sides['Blue']-sides['Red'])<=1
    if mode=='h4_half':assert counts['H4']>=2
    else:assert counts['H4']==0
    registrations=[json.loads(p.read_text()) for p in (out/'process_initialization').glob('*.json')]
    assert len(registrations)==3 and all(r['h4_registered'] and r['episode_audit_installed'] for r in registrations)
    return dict(mode=mode,target_training_seconds=SECONDS,training_elapsed_seconds=duration,
                time_limit_overshoot_seconds=duration-SECONDS,target_epochs=None,reached_target=True,
                audited_episodes=len(audits),training_opponents=dict(counts),learner_sides=dict(sides),registered_processes=3)


def main(out):
    import torch
    from verify_checkpoint import verify
    from prepare_training import WEIGHT_SHA
    dest=out/'checkpoint_check.json'
    try:
        report=verify(out);report.update(check_records(out,report))
        assert hashlib.sha256((out/'Learner-50.pth').read_bytes()).hexdigest()==WEIGHT_SHA
        initial=torch.load(out/'Learner-50.pth',map_location='cpu',weights_only=True)
        zero,=out.glob('training/*/policies/weight_pool/Learner-0.pth')
        actual=torch.load(zero,map_location='cpu',weights_only=True)
        final=torch.load(out/report['checkpoint'],map_location='cpu',weights_only=True)
        assert set(actual)==set(initial)==set(final)
        assert all(torch.equal(actual[k],initial[k]) for k in initial)
        assert any(not torch.equal(final[k],initial[k]) for k in initial)
        report.update(initial_weight_verified=True,initial_weight_sha256=WEIGHT_SHA,changed_from_initial=True,
                      selection='last_numbered_checkpoint_after_normal_time_limit',
                      note='時間目標を揃えた追加学習。CPU独立評価・提出検査は未実行。')
    except Exception as exc:
        dest.write_text(json.dumps(dict(status='failed',reason=str(exc)),ensure_ascii=False));raise
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
