"""ZIPの再現可能な生成と、オフライン環境アーカイブの検査。標準ライブラリのみ。"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import posixpath
import shutil
import socket
import tarfile
import zipfile

VENV = Path('/tmp/defence_submission_venv310')
ZIP_NAME = 'learner50_20260923_candidate.zip'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def find_inputs(root, filename):
    seen = set()
    for directory, dirs, names in os.walk(root, followlinks=True):
        info = os.stat(directory)
        key = (info.st_dev, info.st_ino)
        if key in seen:
            dirs[:] = []
            continue
        seen.add(key)
        if filename in names:
            yield Path(directory)/filename


def make_zip(agent, hashes, destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, 'w', compression=zipfile.ZIP_STORED) as archive:
        for name, expected in sorted(hashes.items()):
            assert Path(name).name == name and name not in ('.', '..')
            path = Path(agent)/('agent_config.json' if name == 'config.json' else name)
            assert sha(path) == expected, name
            info = zipfile.ZipInfo(name, date_time=(2026, 9, 23, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes())
    check_zip(destination, hashes)


def check_zip(path, hashes, expected_zip=None):
    path = Path(path)
    assert path.stat().st_size < 64_000_000
    if expected_zip:
        assert sha(path) == expected_zip, 'ZIP hash mismatch'
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        assert len(names) == len(set(names)) and set(names) == set(hashes)
        for entry in archive.infolist():
            assert '/' not in entry.filename and '\\' not in entry.filename
            assert entry.file_size < 64_000_000
            assert (entry.external_attr >> 16) & 0o170000 == 0o100000
            assert hashlib.sha256(archive.read(entry)).hexdigest() == hashes[entry.filename]


def extract_zip(path, destination, hashes, expected_zip):
    check_zip(path, hashes, expected_zip)
    destination = Path(destination)
    destination.mkdir(parents=True)  # 既存Agentへの上書き禁止。
    with zipfile.ZipFile(path) as archive:
        archive.extractall(destination)


def system_fingerprint():
    return dict(python310_sha256=sha('/usr/bin/python3.10'), machine=platform.machine(),
                libc=list(platform.libc_ver()), os_release_sha256=sha('/etc/os-release'))


def pack_runtime(destination):
    assert VENV.is_dir()
    with tarfile.open(destination, 'w:gz', dereference=False) as archive:
        for path in [VENV]+sorted(VENV.rglob('*')):
            name = str(path.relative_to(VENV.parent))
            # virtualenvのシステムPythonへのリンクだけは実体にする。
            if path.is_symlink() and not path.resolve().is_relative_to(VENV.resolve()):
                assert path.parent == VENV/'bin' and path.resolve() == Path('/usr/bin/python3.10').resolve()
                info = tarfile.TarInfo(name)
                info.size = path.stat().st_size
                info.mode = 0o755
                with path.open('rb') as stream:
                    archive.addfile(info, stream)
            elif path.is_symlink():
                info = tarfile.TarInfo(name)
                info.type = tarfile.SYMTYPE
                info.linkname = os.path.relpath(path.resolve(), path.parent.resolve())
                archive.addfile(info)
            else:
                archive.add(path, arcname=name, recursive=False)


def unpack_runtime(path, expected_sha, expected_system):
    assert sha(path) == expected_sha
    assert system_fingerprint() == expected_system, 'Kaggle base image changed; rebuild the runtime bundle'
    assert not VENV.exists(), 'Fresh session required; runtime directory already exists'
    with tarfile.open(path, 'r:gz') as archive:
        members = archive.getmembers()
        assert len({m.name for m in members}) == len(members)
        for member in members:
            name = PurePosixPath(member.name)
            assert not name.is_absolute() and '..' not in name.parts and name.parts[0] == VENV.name
            assert member.isfile() or member.isdir() or member.issym() or member.islnk()
            if member.issym() or member.islnk():
                assert not PurePosixPath(member.linkname).is_absolute()
                target = posixpath.normpath(posixpath.join(str(name.parent), member.linkname)
                    if member.issym() else member.linkname)
                assert PurePosixPath(target).parts[0] == VENV.name
        archive.extractall(VENV.parent, filter='data')
    assert (VENV/'bin/python').is_file()


def probe_offline():
    probes = []
    for address in ('1.1.1.1', '8.8.8.8'):
        try:
            with socket.create_connection((address, 443), timeout=3):
                pass
        except OSError as exc:
            probes.append(dict(address=address, reachable=False, error=type(exc).__name__))
        else:
            probes.append(dict(address=address, reachable=True))
    assert not any(p['reachable'] for p in probes), 'Internet is reachable. Set Internet Off and Save & Run All.'
    # 到達失敗だけでOffとは断定しない。回収時に保存版metadata.enableInternet=Falseを照合する。
    return dict(probes=probes, requires_saved_metadata_internet_off=True)
