"""同CPUの元/候補全行動SHAと通常validator原票を独立照合する。"""
import json
from pathlib import Path
import sys
from check_result import check_result
from static_mask import EXPECTED_AST_SHA256


def read(path):
    return json.loads(Path(path).read_text())


def check_pair(original, candidate):
    original, candidate = Path(original), Path(candidate)
    cards = [read(p / 'card.json') for p in (original, candidate)]
    assert cards[0] | {'variant': 'static_mask'} == cards[1]
    profiles = [read(p / 'profile.json') for p in (original, candidate)]
    checked = [check_result(p, c) for p, c in zip((original, candidate), cards)]
    for path, card, profile in zip((original, candidate), cards, profiles):
        assert profile['status'] == 'whole_game_complete' and profile['card'] == card
        assert profile['kind'] == 'whole' and profile['exception'] is None
        assert profile['python_version'] == [3, 10, 12] and len(profile['cpu_affinity']) == 4
        assert profile['finite_model_state'] and profile['state_tensors'] == 315 and profile['model_count'] == 1
        assert profile['first_state_hash'] == profile['final_state_hash'] == profile['hashes']['model']
        assert profile['trajectory'] and profile['forward_calls'] > 0
        assert not profile['model_warmup'] and profile['includes_first_model_load']
        if card['variant'] == 'static_mask':
            scope, = profile['mask_scope']
            assert scope['source_sha256'] == EXPECTED_AST_SHA256 and scope['restored']
            assert scope['entries'] == scope['exits'] and scope['static_calls'] > 0 and scope['fallback_calls'] == 0
        else:
            assert not profile['mask_scope']
    assert profiles[0]['hashes'] == profiles[1]['hashes'], '初回全7SHA不一致'
    assert profiles[0]['trajectory'] == profiles[1]['trajectory'], '全行動の観測/NN/hidden/行動/乱数不一致'
    results = [read(p / '0/validation_results.json') for p in (original, candidate)]
    for field in ('status', 'own', 'win', 'loss', 'draw'):
        assert results[0][field] == results[1][field], field
    details = [next(iter(r['details'].values())) for r in results]
    for field in ('scores', 'endReason', 'diagnostics'):
        assert details[0][field] == details[1][field], field
    assert checked[0]['scores'] == checked[1]['scores'] and checked[0]['end_reason'] == checked[1]['end_reason']
    return dict(status='whole_game_pair_identical', condition=cards[0]['condition'], color=cards[0]['color'],
                team_actions=len(profiles[0]['trajectory']), scores=checked[0]['scores'],
                performance_samples_added=0, candidate_selected=False, auto_adopt=False)


if __name__ == '__main__':
    assert sys.version_info[:2] == (3, 10)
    report = check_pair(sys.argv[1], sys.argv[2])
    Path(sys.argv[3]).write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(report, flush=True)
