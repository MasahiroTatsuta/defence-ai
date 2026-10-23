"""固定C0のうち重みと照合metadataだけを交換する。モデルの読込みはしない。"""
from pathlib import Path
import shutil
from pool_data import read, save, sha


def checkpoint(item, inputs='/kaggle/input'):
    from artifacts import find_inputs
    matches = [p for p in find_inputs(inputs, 'candidate_certificate.json') if sha(p) == item['certificate_sha256']]
    if len(matches) != 1:
        raise ValueError('fixed certificate missing or ambiguous')
    source = matches[0]
    cert = read(source)
    if cert != item['certificate']:
        raise ValueError('certificate changed')
    weight = (source.parent / cert['checkpoint']).resolve()
    if not weight.is_relative_to(source.parent.resolve()) or sha(weight) != item['members']['model.pth']:
        raise ValueError('fixed checkpoint path/hash differs')
    return weight


def package(base, target, label, binding):
    shutil.copytree(base, target)
    expected = binding['packages'][label]['members']
    if label != 'C0':
        item = binding['packages'][label]
        shutil.copyfile(checkpoint(item), target / 'model.pth')
        (target / 'checkpoint.json').write_text(item['checkpoint_json'])
    actual = {p.name: sha(p) for p in target.iterdir() if p.is_file()}
    if actual != expected:
        raise ValueError('projected package differs: ' + label)
    return actual


def materialize(base_repo, work, card, binding):
    base_repo, work = Path(base_repo), Path(work)
    base = base_repo / 'FinalL50'
    if {p.name: sha(p) for p in base.iterdir() if p.is_file()} != binding['c0_members']:
        raise ValueError('C0 base differs')
    projection = {'PoolFocal': package(base, work / 'PoolFocal', card['variant'], binding)}
    op = card['opponent']
    projection['PoolOpponent'] = package(base, work / 'PoolOpponent', op if op in ('C0','A25','B26') else 'C0', binding)
    for name in ('src', 'Agents', 'H4', 'validate.py', 'common'):
        source = (base_repo / name).resolve()
        if not source.exists():
            raise FileNotFoundError(name)
        (work / name).symlink_to(source, target_is_directory=source.is_dir())
    return projection
