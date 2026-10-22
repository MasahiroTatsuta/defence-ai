"""CSV/既監査scoreの独立照合。標準ライブラリのみ。"""
from collections import Counter, defaultdict
import csv
from decimal import Decimal, localcontext
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    proof = json.loads((HERE / 'verification.json').read_bytes())
    for name, digest in proof['source_pins'].items():
        assert sha(ROOT / name) == digest, name
    for name, digest in proof['output_sha256'].items():
        assert sha(HERE / name) == digest, name
    rows = list(csv.DictReader((HERE / 'cards.csv').open()))
    original = json.loads((ROOT / 'experiments/2026-10-21_r0-extra-rest/independent_rows.json').read_bytes())
    original = {r['card_id']: r for r in original}
    assert len(rows) == len(original) == len({r['card_id'] for r in rows}) == 840
    for row in rows:
        old = original[row['card_id']]
        assert Decimal(row['score']) == Decimal(str(old['score']))
        for key in ['phase', 'color', 'opponent', 'variant', 'pair_id']:
            assert row[key] == old[key]
        assert int(row['seed']) == old['seed']
    diag = json.loads((HERE / 'diagnosis.json').read_bytes())['controlled']
    for variant, expected_losses, alive, no_attack, pre_shot in [('R0', 99, 62, 54, 57), ('C0', 213, 178, 177, 86)]:
        subset = [r for r in rows if r['variant'] == variant]
        losses = [r for r in subset if r['result'] == 'loss']
        group = diag[variant]
        assert len(subset) == group['matches'] == 420
        assert dict(Counter(r['result'] for r in subset)) == group['outcomes']
        assert len(losses) == group['losses_with_own_escort_hit'] == expected_losses
        assert sum(Decimal(r['own_alives']) in [3, 4] for r in losses) == group['loss_with_3_or_4_fighters_alive'] == alive
        assert sum(int(r['enemy_escort_target_shots']) == 0 for r in losses) == group['losses_without_enemy_escort_target_shot'] == no_attack
        assert sum(int(r['shots_at_fatal_shooter_before_launch']) > 0 for r in losses) == pre_shot
        assert all(r['own_escort_first_hit_time'] and r['own_escort_crash'] == 'False' for r in losses)
    assert all(r['fatal_shooter_hit_or_crash_before_escort_hit'] == 'False' for r in rows if r['variant'] == 'R0' and r['result'] == 'loss')
    estimates = {}
    with localcontext() as ctx:
        ctx.prec = 50
        for phase, ops, mean_ref, se_ref in [
            ('primary', ['H4', 'C0'], '0.14641752445310105', '0.02089114225720356'),
            ('extra', ['A25', 'B26'], '0.14660579238676474', '0.021539209140222542')]:
            pairs = defaultdict(dict)
            for r in rows:
                if r['phase'] == phase and r['opponent'] in ops:
                    pairs[r['pair_id']][r['variant']] = r
            seeds = defaultdict(list)
            for pair in pairs.values():
                a, b = pair['R0'], pair['C0']
                seeds[a['seed']].append(Decimal(a['score']) - Decimal(b['score']))
            assert len(seeds) == 50 and all(len(v) == 4 for v in seeds.values())
            units = [sum(v) / 4 for v in seeds.values()]
            mean = sum(units) / len(units)
            se = (sum((x - mean) ** 2 for x in units) / (len(units) - 1) / len(units)).sqrt()
            assert abs(mean - Decimal(mean_ref)) < Decimal('1e-14')
            assert abs(se - Decimal(se_ref)) < Decimal('1e-14')
            estimates[phase] = dict(seeds=50, paired_difference=str(mean), se=str(se))
    for name in ['result.md', 'next_plan.md']:
        for link in re.findall(r'\]\(([^)]+)\)', (HERE / name).read_text()):
            if not link.startswith(('http:', 'https:', '#')):
                target = HERE / link.split('#')[0]
                # この検査自身の出力だけは直後に生成する。他の参照欠損は拒否。
                assert target.exists() or target == HERE / 'independent_verification.json', link
    result = dict(status='passed', cards=840, consumed_source_files=proof['consumed_raw_files'],
                  events=proof['expanded_event_rows'], source_pins=len(proof['source_pins']),
                  decimal_paired_seed_estimates=estimates, verifier_sha256=sha(Path(__file__)),
                  analysis_proof_sha256=sha(HERE / 'verification.json'), new_matches=0)
    (HERE / 'independent_verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
