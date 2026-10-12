"""固定runtimeのTorch実装2ファイルだけを読む。sourceを実行/importしない。"""
import hashlib
import json
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def extract():
    campaign = json.loads((HERE.parent / '2026-10-12_v110-forward-detail/campaign.json').read_text())
    bundle = ROOT / 'experiments/2026-10-12_simulator-v110-cpu-smoke/recovered/files/v110_cpu_smoke_20261011T174313Z_c28c9d/v110_runtime_bundle'
    runtime = bundle / 'runtime.tar.gz'
    digest = hashlib.sha256()
    with runtime.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    assert digest.hexdigest() == campaign['runtime_sha256']
    destination = HERE / 'runtime-source'
    destination.mkdir(exist_ok=True)
    targets = {'site-packages/torch/nn/functional.py': 'functional.py',
               'site-packages/torch/__init__.py': 'torch_init.py'}
    found = {}
    with tarfile.open(runtime, 'r|gz') as archive:
        for item in archive:
            suffix = next((name for name in targets if item.name.endswith(name)), None)
            if suffix is None:
                continue
            assert item.isfile() and item.size < 1000000
            data = archive.extractfile(item).read()
            path = destination / targets[suffix]
            if path.exists():
                assert path.read_bytes() == data
            else:
                path.write_bytes(data)
            found[path.name] = dict(archive_member=item.name, bytes=len(data),
                                    sha256=hashlib.sha256(data).hexdigest())
            if len(found) == len(targets):
                break
    assert len(found) == 2
    manifest = dict(runtime_sha256=campaign['runtime_sha256'], files=found,
                    stdlib_read_only=True, source_executed=False, runtime_archive_sha256_rechecked=True)
    (destination / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print('固定runtimeのSHAと2実装ソースを照合。sourceの実行/importなし。', flush=True)


if __name__ == '__main__':
    extract()
