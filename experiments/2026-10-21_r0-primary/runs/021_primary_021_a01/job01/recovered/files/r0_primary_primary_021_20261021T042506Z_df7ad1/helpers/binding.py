"""固定Phase1原票から支持イベントを機械選択。スコア/真の役割は読まない。"""
from pathlib import Path

from evidence import digest, read, rows, sha
from shadow import nr1


def safe(root, name):
    assert name and not Path(name).is_absolute() and '..' not in Path(name).parts
    path = root/name
    assert path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root.resolve()), name
    return path


def verify_roots(roots, proofs):
    assert set(roots) == set(proofs) == {str(i) for i in range(1,9)}
    full = cold = 0
    for key, root in roots.items():
        proof = proofs[key]
        for name in ('phase1_receipt.json','campaign.json','evidence_inventory.json','mechanical_support.json'):
            if name in proof['files_sha256']: assert sha(safe(root,name)) == proof['files_sha256'][name]
        receipt = read(root/'phase1_receipt.json')
        assert receipt['status'] == 'worker_verified_pending_recovery' and receipt['job'] == int(key)
        assert receipt['inventory_sha256'] == sha(root/'evidence_inventory.json')
        assert receipt['campaign_sha256'] == sha(root/'campaign.json')
        assert receipt['verification_python'][:2] == [3,10]
        assert receipt['performance_samples_added'] == 0
        for name, expected in read(root/'evidence_inventory.json').items():
            assert sha(safe(root,name)) == expected, name
        assert read(root/'environment.json') == read(root/'campaign.json')['bundle_environment']
        assert read(root/'summary.json')['status'] == 'job_complete_pending_recovery'
        full += receipt['verified_full_matches']; cold += receipt['verified_cold_prefix']
    assert (cold, full) == (12,20)
    support = read(roots['8']/'mechanical_support.json')
    assert support['supported_branch'] == 'NR1' and support['selection_uses_scores'] is False
    return dict(cold=cold, full=full)


def select_events(roots):
    events = []
    for key, root in roots.items():
        for dest in sorted((root/'matches').iterdir()):
            card = read(dest/'card.json')
            if (card['phase'] == 'cold_prefix' or card['variant'] != 'recorded'
                or card['focal'] != 'L50' or card['opponent'] != 'BenchMark'): continue
            for index, row in enumerate(rows(dest/'decisions.jsonl.gz')):
                if row['kind'] != 'L50': continue
                assert row['NR1'] == nr1(row['original_action'][0]['target'], row['NR1_candidates'])
                if not row['NR1']['changed']: continue
                assert row['gates']['fire_accepted'] and row['team'] == card['color']
                events.append(dict(seed=card['seed'], opponent=card['opponent'], color=card['color'],
                    time=row['time'], asset=row['asset'], job=int(key),
                    match_path=str(dest.relative_to(root)), row=index,
                    decision_sha256=sha(dest/'decisions.jsonl.gz'), row_sha256=digest(row),
                    original_target=row['NR1']['original_target'], proposed_target=row['NR1']['proposed_target']))
    key = lambda e: (e['seed'],e['opponent'],e['time'],e['asset'])
    return {color:min((e for e in events if e['color'] == color),key=key) for color in ('Red','Blue')}


def input_roots(inputs, proofs):
    from artifacts import find_inputs
    roots = {}
    for path in find_inputs(inputs,'phase1_receipt.json'):
        actual = sha(path)
        matches = [key for key,p in proofs.items() if p['files_sha256']['phase1_receipt.json'] == actual]
        if not matches: continue
        key, = matches
        assert key not in roots, 'duplicate Phase1 input'
        roots[key] = path.parent
    verify_roots(roots,proofs)
    return roots
