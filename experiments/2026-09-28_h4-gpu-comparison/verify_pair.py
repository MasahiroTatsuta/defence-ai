"""両条件の設定差、共通番号の配置・性能、初期値と完了状態を照合。torch不要。"""
import json
from pathlib import Path
import sys
import yaml
from prepare_pair import ARMS,normalized


def main(out):
    dest=out/'comparison_check.json'
    try:
        configs={arm:yaml.safe_load((out/arm/'training_config.yaml').read_text()) for arm in ARMS}
        assert normalized(configs['A_control'])==normalized(configs['B_h4'])
        reports={arm:json.loads((out/arm/'checkpoint_check.json').read_text()) for arm in ARMS}
        assert all(r['status']=='passed' and r['reached_target'] and r['initial_weight_verified'] for r in reports.values())
        assert reports['A_control']['initial_weight_sha256']==reports['B_h4']['initial_weight_sha256']
        for color in ('Blue','Red'):
            pre=json.loads((out/'B_h4'/f'preflight_{color}.json').read_text())
            assert pre['status']=='passed' and pre['all_h4_actions_equal']
        cards={arm:{a['match_info']['comparison']['index']:a['match_info'] for a in
                    (json.loads(p.read_text()) for p in (out/arm/'episode_audit').glob('*.json'))} for arm in ARMS}
        common=sorted(cards['A_control'].keys()&cards['B_h4'].keys());assert len(common)>14
        for i in common:
            a=cards['A_control'][i];b=cards['B_h4'][i]
            assert a['common']==b['common'],('asset spec mismatch',i)
            for team in ('Blue','Red'):assert a['teams'][team]['InitialState']==b['teams'][team]['InitialState'],('placement mismatch',i,team)
        gap=abs(reports['A_control']['training_elapsed_seconds']-reports['B_h4']['training_elapsed_seconds'])
        report=dict(status='passed_pending_recovery',arms=reports,matched_initial_cards=len(common),
                    training_duration_gap_seconds=gap,timing_review_required=gap>300,
                    note='同じ3時間目標、実停止時間差も記録。300秒超の差は回収時に比較条件を再検討。強さはCPU独立評価前。')
    except Exception as exc:
        dest.write_text(json.dumps(dict(status='failed',reason=str(exc)),ensure_ascii=False));raise
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
