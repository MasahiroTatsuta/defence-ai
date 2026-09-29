"""GPU更新、初期重み一致、H4両陣営・既存相手の試合生成を照合。"""
import csv
import json
from pathlib import Path
import sys
import torch
from verify_checkpoint import verify
from prepare_training import WEIGHT_SHA


def coverage(rows):
    seen=set()
    for row in rows:
        blue,red=row['Blue'],row['Red']
        if blue.startswith('H4'):seen.add('H4_Blue')
        if red.startswith('H4'):seen.add('H4_Red')
        if blue.startswith('Initial') or red.startswith('Initial'):seen.add('Initial')
        if blue.startswith('Learner') and red.startswith('Learner'):seen.add('Self')
    assert seen>={'H4_Blue','H4_Red','Initial','Self'},('missing match coverage',seen)
    return sorted(seen)


def main(out):
    try:
        report=verify(out);assert report['epoch']>=2 and report['reached_target']
        for color in ('Blue','Red'):
            pre=json.loads((out/('preflight_'+color+'.json')).read_text())
            assert pre['status']=='passed' and pre['all_h4_actions_equal'] and pre['initial_weight_sha256']==WEIGHT_SHA
        initial=torch.load(out/'Learner-50.pth',map_location='cpu',weights_only=True)
        zero,=out.glob('training/*/policies/weight_pool/Learner-0.pth')
        actual=torch.load(zero,map_location='cpu',weights_only=True)
        assert set(actual)==set(initial) and all(torch.equal(actual[k],initial[k]) for k in initial),'training did not start from Learner-50'
        final=torch.load(out/report['checkpoint'],map_location='cpu',weights_only=True)
        assert set(final)==set(initial) and any(not torch.equal(final[k],initial[k]) for k in initial),'no weight change'
        rows=[]
        for p in out.glob('training/*/matches/matches*.csv'):
            with p.open() as f:rows.extend(csv.DictReader(f))
        seen=coverage(rows)
        audits=[json.loads(p.read_text()) for p in (out/'episode_audit').glob('*.json')]
        assert len(audits)>=len(rows)>0
        assert all(a['h4_excluded_from_learning'] and a['trainable_players']==4 and a['steps']>0 for a in audits)
        report.update(initial_weight_verified=True,initial_weight_sha256=WEIGHT_SHA,changed_from_initial=True,
                      match_coverage=seen,audited_episodes=len(audits),h4_excluded_from_learning=True,
                      note='H4混合・Learner-50初期値のGPU疎通完了。強さ/提出互換性の評価ではない。')
    except Exception as exc:
        (out/'checkpoint_check.json').write_text(json.dumps(dict(status='failed',reason=str(exc)),ensure_ascii=False));raise
    (out/'checkpoint_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
