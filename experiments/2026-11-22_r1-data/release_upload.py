"""pack.py で作ったZIPを、同じ非公開リポジトリのGitHub Release `r1-data-v1` へ上げ、取り直してSHAを照合する（AGENTS.md：大きいデータは2GB未満のZIPでRelease、台帳だけGitへ）。
手元の元データ（各実験の回収原票）は消さない。作業dirのZIPは、照合に合格したあと消してよい（元データから pack.py で作り直せる）。"""
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = 'MasahiroTatsuta/defence-ai'
TAG = 'r1-data-v1'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    m = json.loads((HERE / 'pack_manifest.json').read_text()); work = Path(m['work_dir'])
    files = [work / p['name'] for p in m['parts']]
    for f, p in zip(files, m['parts']):
        assert f.stat().st_size == p['bytes'] < 2 * 1024 ** 3 and sha(f) == p['sha256'], f
    exists = subprocess.run(['gh', 'release', 'view', TAG, '-R', REPO], capture_output=True).returncode == 0
    notes = f"R1学習データ（{m['matches']}試合の calls.jsonl.xz、無圧縮ZIP）。台帳は experiments/2026-11-22_r1-data/pack_manifest.json"
    if not exists:
        subprocess.run(['gh', 'release', 'create', TAG, '-R', REPO, '--title', TAG, '--notes', notes], check=True)
    have = json.loads(subprocess.run(['gh', 'release', 'view', TAG, '-R', REPO, '--json', 'assets'], check=True, capture_output=True, text=True).stdout)['assets']
    names = {a['name'] for a in have}
    for f in files:
        if f.name not in names:
            subprocess.run(['gh', 'release', 'upload', TAG, str(f), '-R', REPO], check=True)
    verified = []
    with tempfile.TemporaryDirectory(dir='/private/tmp') as tmp:
        for p in m['parts']:
            subprocess.run(['gh', 'release', 'download', TAG, '-R', REPO, '-p', p['name'], '-D', tmp], check=True)
            got = Path(tmp) / p['name']; assert got.stat().st_size == p['bytes'] and sha(got) == p['sha256'], p['name']
            got.unlink(); verified.append(dict(name=p['name'], bytes=p['bytes'], sha256=p['sha256']))
            print('verified', p['name'], flush=True)
    (HERE / 'release_verified.json').write_text(json.dumps(dict(status='uploaded_and_redownload_verified', repo=REPO, tag=TAG, parts=verified,
                                                               pack_manifest_sha256=sha(HERE / 'pack_manifest.json')), ensure_ascii=False, indent=1) + '\n')


if __name__ == '__main__':
    main()
