"""train_r1.side_samples：同じ試合の重複を1つにまとめ、基準は同じ腕・相手・色のseedをまたいだ平均（少なければ0.5／相手・色の平均）。torch不要。"""
import sys, types
sys.modules.setdefault('r1lib', types.ModuleType('r1lib'))
from train_r1 import side_samples, holdout


def side(score, rows=600, ov=None, team='Red', module='SubmissionAgent'):
    return dict(module=module, team=team, score=score, rows=rows, overridden_rows=ov or {'turn': 100})


def match(exp, cid, seed, opp, variant, sides):
    return dict(experiment=exp, card=dict(card_id=cid, seed=seed, opponent=opp, variant=variant), sides=sides, files_sha256={})


def main():
    idx = []
    for i in range(12):  # 同じseedで腕P1/W1が同じ試合（得点・行数・上書きが同じ）→1つにまとめる
        s = 0.9 if i % 2 else 0.3
        idx.append(match('e', f'G_{i}_P1', 100 + i, 'B26', 'P1', [side(s)]))
        idx.append(match('e', f'G_{i}_W1', 100 + i, 'B26', 'W1', [side(s)]))
    idx.append(match('e', 'H_0', 500, 'W1', 'D2', [side(0.7, team='Blue')]))
    idx.append(match('z', 'Z_self', 600, 'S1a', 'S1a', [side(0.6), side(0.4, team='Blue', module='OpponentAgent')]))
    out = side_samples(idx)
    assert len(out) == 12 + 1 + 2, len(out)  # 24陣営のうち12は重複
    g = [o for o in out if o['match']['card']['opponent'] == 'B26']
    assert all(o['baseline_kind'] == 'variant_opponent_color_mean' for o in g)  # P1（残った側）だけで12陣営≥10
    assert abs(sum(o['advantage'] for o in g)) < 1e-12 and {round(abs(o['advantage']), 9) for o in g} == {0.3}
    h = [o for o in out if o['match']['card']['card_id'] in ('H_0', 'Z_self')]
    assert all(o['baseline_kind'] == 'R0_lineage_opponent_half' for o in h) and sorted(round(o['advantage'], 9) for o in h) == [-0.1, 0.1, 0.2]
    assert holdout(idx[0]) == holdout(dict(idx[0])) and sum(holdout(m) for m in idx) < len(idx)
    print('sample test passed: duplicates merged, cross-seed baseline, H/self-play 0.5')


if __name__ == '__main__':
    main()
