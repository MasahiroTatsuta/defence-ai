"""署名ではなく事前固定SHAで前回Outputを照合し、検証済みprefixだけを引き継ぐ。"""
import copy
import json
from pathlib import Path
import shutil

from artifacts import find_inputs, sha
from check_outputs import check_outputs, check_pair
from check_result import check_result
from trace_io import save


def read(path):
    return json.loads(Path(path).read_text())


def restore_prefix(root, out, state, spec):
    expected = spec['resume']; out = Path(out)
    sources = [p.parent for p in find_inputs(root, 'summary.json')
               if p.parent.name == expected['run_id'] and sha(p) == expected['files']['summary.json']]
    assert len(sources) == 1, 'defence-ai8保存版2のOutputをInputへ追加してください'
    source = sources[0]
    for name, digest in expected['files'].items():
        assert sha(source/name) == digest, ('previous Output hash mismatch', name)
    previous = read(source/'summary.json'); old_spec = read(source/'comparison_spec.json')
    assert previous['status'] == 'failed' and previous['error_matches'] == 1
    assert previous['active_match'] == expected['failed_card']
    for key in ('schedule','candidates','opponents','colors','seeds','weight_manifest','checkpoint_text'):
        assert old_spec[key] == spec[key], ('comparison conditions changed', key)
    assert len(previous['matches']) == expected['completed_matches'] == 33
    rows = copy.deepcopy(previous['matches'])
    for index, row in enumerate(rows):
        assert [row[k] for k in ('phase','seed','color','opponent','candidate')] == spec['schedule'][index]
        directory = source/row['directory']
        checked = dict(check_result(directory, row['color']), **check_outputs(directory, row))
        assert all(row[k] == value for k,value in checked.items()), 'previous match check changed'
        hashes = read(directory/'agent_manifest.json')
        assert hashes['model.pth'] == spec['weight_manifest']['candidates'][row['candidate']]['sha256'] == row['weight_sha256']
    assert len(previous['paired_checks']) == 11
    for pair in previous['paired_checks']:
        paths = {r['candidate']:source/r['directory'] for r in rows
                 if all(r[k] == pair[k] for k in ('phase','seed','color','opponent'))}
        assert set(paths) == set(spec['candidates'])
        for candidate in ('A26','B42'):
            assert check_pair(paths['L50'], paths[candidate])
    # 全検査後にコピー。失敗した34戦目の原本はmatchesへ混ぜず、再現確認用に分離。
    for row in rows:
        target = out/row['directory']; target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copytree(source/row['directory'], target)
    failed = out/'previous_failed_match'
    shutil.copytree(source/'matches'/expected['failed_card'], failed)
    save(out/'resume_source_summary.json', previous)
    save(out/'resume_source_spec.json', old_spec)
    save(out/'resume_check.json', dict(status='passed', source_run=source.name, source_kernel=expected['kernel'],
        source_version=expected['version'], hashes_verified=len(expected['files']), inherited_matches=33,
        inherited_pair_checks=11, previous_status='failed', previous_error_matches=1))
    state.update(matches=rows, paired_checks=copy.deepcopy(previous['paired_checks']), inherited_matches=33,
                 previous_run=source.name, previous_status='failed', previous_error_matches=1,
                 replay_verified=False, error_matches=0)
    return failed
