"""入力をSHAで固定。許可したファイルだけを読み、作業コピーの重みを交換する。"""
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

from artifacts import find_inputs

MANIFEST = 'cpu_weights_manifest.json'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prepare_weights(root, dest, spec):
    dest = Path(dest)
    assert not dest.exists(), '重みの準備は新しいセッションで実行してください'
    expected = spec['weight_manifest']
    sources = []
    for path in find_inputs(root, MANIFEST):
        if json.loads(path.read_text()) == expected:
            sources.append(('directory', path.parent))
    for path in find_inputs(root, spec['weight_zip_name']):
        if sha(path) == spec['weight_zip_sha256']:
            sources.append(('zip', path))
    if not sources:
        raise ValueError('3重みの入力Datasetが見つからないかSHAが異なります。指定ZIPを追加してください')
    kind, source = sources[0]
    # 全ての内容を検査してから作業先を作る。pickle/torchをホスト側では読まない。
    blobs = {}
    names = [m['file'] for m in expected['candidates'].values()]
    if kind == 'zip':
        with zipfile.ZipFile(source) as archive:
            assert sorted(archive.namelist()) == sorted(names + [MANIFEST])
            assert json.loads(archive.read(MANIFEST)) == expected
            for meta in expected['candidates'].values():
                assert archive.getinfo(meta['file']).file_size == meta['bytes']
                blobs[meta['file']] = archive.read(meta['file'])
    else:
        for meta in expected['candidates'].values():
            path = source / meta['file']
            assert path.stat().st_size == meta['bytes']
            blobs[meta['file']] = path.read_bytes()
    for meta in expected['candidates'].values():
        assert hashlib.sha256(blobs[meta['file']]).hexdigest() == meta['sha256'], meta['file']
    dest.mkdir()
    for name, blob in blobs.items():
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blob)
    (dest / MANIFEST).write_text(json.dumps(expected, ensure_ascii=False, indent=2) + '\n')
    return dict(kind=kind, source=str(source), manifest=expected)


def activate(candidate, weights, agent, spec, base_spec):
    agent, weights = Path(agent), Path(weights)
    meta = spec['weight_manifest']['candidates'][candidate]
    source = weights / meta['file']
    assert sha(source) == meta['sha256']
    for name, digest in base_spec['agent_files'].items():
        if name not in ('model.pth', 'checkpoint.json'):
            assert sha(agent / name) == digest, name
    shutil.copyfile(source, agent / 'model.pth.tmp')
    (agent / 'model.pth.tmp').replace(agent / 'model.pth')
    checkpoint = spec['checkpoint_text'][candidate]
    (agent / 'checkpoint.json.tmp').write_text(checkpoint)
    (agent / 'checkpoint.json.tmp').replace(agent / 'checkpoint.json')
    expected = dict(base_spec['agent_files'], **{
        'model.pth': meta['sha256'],
        'checkpoint.json': hashlib.sha256(checkpoint.encode()).hexdigest()})
    for name, digest in expected.items():
        assert sha(agent / name) == digest, name
    assert json.loads(checkpoint)['sha256'] == meta['sha256']
    return expected
