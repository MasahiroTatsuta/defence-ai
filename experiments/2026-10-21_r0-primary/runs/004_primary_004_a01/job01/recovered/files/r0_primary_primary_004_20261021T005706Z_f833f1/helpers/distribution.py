"""同名・同版の配布wheelをSHAで選別する。標準ライブラリのみ。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sysconfig
import zipfile


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def verify_distribution(directory, manifest):
    directory = Path(directory)
    expected = dict(manifest['wheels'], **{'requirements.txt': manifest['requirements_sha256']})
    for name, expected_sha in expected.items():
        if Path(name).name != name or not (directory / name).is_file() or sha(directory / name) != expected_sha:
            raise ValueError(f'配布版{manifest["distribution_version"]}のSHA不一致または欠損: {directory / name}')
    return directory


def select_distribution(root, manifest, explicit=None):
    if explicit:
        return verify_distribution(explicit, manifest)
    found, seen = [], set()
    for directory, dirs, files in os.walk(root, followlinks=True):
        identity = os.stat(directory)
        identity = (identity.st_dev, identity.st_ino)
        if identity in seen:
            dirs[:] = []
            continue
        seen.add(identity)
        if not any(n.startswith('asrcaisim1-') and n.endswith('.whl') for n in files):
            continue
        try:
            found.append(verify_distribution(directory, manifest))
        except ValueError:
            continue
    if len(found) != 1:
        raise ValueError(f'配布版{manifest["distribution_version"]}のwheelを一意に選べません（{len(found)}候補）。'
                         '新配布Inputを追加するか、DIST_DIRを明示してください。')
    return found[0]


def verify_installed_wheels(directory, manifest, site_packages=None):
    """版表示ではなく、インストール済みPython/C++/設定bytesを新wheelと照合する。"""
    directory = verify_distribution(directory, manifest)
    site = Path(site_packages or sysconfig.get_paths()['purelib'])
    report = {}
    for name, expected_sha in manifest['wheels'].items():
        checked = 0
        with zipfile.ZipFile(directory / name) as wheel:
            for entry in wheel.infolist():
                if entry.is_dir() or entry.filename.endswith('.dist-info/RECORD'):
                    continue
                relative = Path(entry.filename)
                if relative.is_absolute() or '..' in relative.parts or '.data' in relative.parts:
                    raise ValueError(f'未対応のwheel内パス: {entry.filename}')
                installed = site / relative
                if not installed.is_file() or sha(installed) != hashlib.sha256(wheel.read(entry)).hexdigest():
                    raise ValueError(f'新wheelとインストール済みファイルのSHA不一致: {entry.filename}')
                checked += 1
        report[name] = dict(sha256=expected_sha, installed_files_checked=checked)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--root', type=Path, default=Path('/kaggle/input'))
    parser.add_argument('--directory', default=None)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    print(select_distribution(args.root, manifest, args.directory))


if __name__ == '__main__':
    main()
