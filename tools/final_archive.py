"""プロジェクト終了時の全退避（2026-12-18）。Git に入っていない全ファイル（.venv を除く）を
1.5GB 以下の ZIP に分けて非公開 GitHub Release `final-2026-12-18` へ上げ、GitHub 側の SHA256（asset digest）と照合する。

  python3 -B tools/final_archive.py plan     # 対象の一覧・SHA・分割を台帳 ledger.jsonl.gz に書く
  python3 -B tools/final_archive.py run      # 分割ごとに build → 中身の検査 → upload → digest 照合 → 作業ZIPを消す
  python3 -B tools/final_archive.py status   # 合格した分割の数

台帳（experiments/2026-12-18_final-archive/ledger.jsonl.gz）は1行1ファイル：path, size, sha256, mtime, part。
build は各ファイルを読みながら SHA256 を取り直して台帳と比べ、ZIP を閉じた後に testzip で CRC を検査する。
復元：Release から part を取り、`unzip -o defence-ai-final-partNN.zip -d <repo root>`（パスはリポジトリ直下からの相対）。
"""
import gzip, hashlib, json, os, subprocess, sys, time, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = 'MasahiroTatsuta/defence-ai'
TAG = 'final-2026-12-18'
OUT = ROOT / 'experiments/2026-12-18_final-archive'
LEDGER = OUT / 'ledger.jsonl.gz'
WORK = Path('/private/tmp/defence-ai-final-archive')
PART_LIMIT = 1_500_000_000
STORED = ('.gz', '.zip', '.pth', '.pt', '.xz', '.bundle', '.whl', '.tar', '.tgz', '.png', '.jpg', '.npz', '.7z')


def sha(path, buf=1 << 22):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while chunk := f.read(buf):
            h.update(chunk)
    return h.hexdigest()


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + '\n')
    tmp.replace(path)


def git_list(*args):
    r = subprocess.run(['git', 'ls-files', '-z', *args], cwd=ROOT, capture_output=True, check=True)
    return {p for p in r.stdout.decode().split('\0') if p}


def targets():
    files = git_list('--others', '--exclude-standard') | git_list('--others', '--exclude-standard', '--ignored')
    files = {p for p in files if not p.startswith('.venv/') and not p.startswith('experiments/2026-12-18_final-archive/')}
    assert not files & git_list(), 'tracked file in the archive list'
    return sorted(p for p in files if (ROOT / p).is_file() and not (ROOT / p).is_symlink())


def load_ledger():
    with gzip.open(LEDGER, 'rt') as f:
        return [json.loads(line) for line in f]


def plan():
    rows, part, acc = [], 1, 0
    paths = targets()
    for i, p in enumerate(paths):
        st = (ROOT / p).stat()
        if acc and acc + st.st_size > PART_LIMIT:
            part, acc = part + 1, 0
        acc += st.st_size
        rows.append(dict(path=p, size=st.st_size, sha256=sha(ROOT / p), mtime=int(st.st_mtime), part=part))
        if i % 20000 == 0:
            print('hashed', i, '/', len(paths), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(LEDGER, 'wt') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n')
    summary = dict(created=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), files=len(rows),
                   bytes=sum(r['size'] for r in rows), parts=part, ledger_sha256=sha(LEDGER), release=TAG,
                   excluded=['.venv/ (作り直せる)', 'Git 管理のファイル（origin/main にある）'])
    save(OUT / 'plan.json', summary)
    print(json.dumps(summary, ensure_ascii=False))


def part_name(i):
    return f'defence-ai-final-part{i:02d}.zip'


def build(i, rows):
    WORK.mkdir(parents=True, exist_ok=True)
    zp = WORK / part_name(i)
    tmp = zp.with_suffix('.zip.tmp')
    with zipfile.ZipFile(tmp, 'w', allowZip64=True) as zf:
        for r in rows:
            src = ROOT / r['path']
            zi = zipfile.ZipInfo(r['path'], date_time=time.localtime(max(r['mtime'], 315532800))[:6])
            zi.compress_type = zipfile.ZIP_STORED if r['path'].lower().endswith(STORED) else zipfile.ZIP_DEFLATED
            zi.external_attr = (os.stat(src).st_mode & 0xFFFF) << 16
            h = hashlib.sha256()
            with open(src, 'rb') as f, zf.open(zi, 'w', force_zip64=r['size'] > 2**31) as w:
                while chunk := f.read(1 << 22):
                    h.update(chunk)
                    w.write(chunk)
            if h.hexdigest() != r['sha256']:
                raise SystemExit(f'SHA changed since plan: {r["path"]}')
    with zipfile.ZipFile(tmp) as zf:
        bad = zf.testzip()
        names = zf.namelist()
    if bad or names != [r['path'] for r in rows]:
        raise SystemExit(f'zip check failed part {i}: bad={bad}')
    tmp.replace(zp)
    return zp


def remote_assets():
    r = subprocess.run(['gh', 'api', f'repos/{REPO}/releases/tags/{TAG}'], capture_output=True, text=True)
    if r.returncode:
        return None
    return {a['name']: a for a in json.loads(r.stdout)['assets']}


def ensure_release(n_parts):
    if remote_assets() is None:
        subprocess.run(['gh', 'release', 'create', TAG, '-R', REPO, '--title', 'Final archive 2026-12-18 (all untracked data at project end)',
                        '--notes', f'プロジェクト終了時の Git 管理外データ全部（.venv を除く）。{n_parts} 分割。台帳は experiments/2026-12-18_final-archive/ledger.jsonl.gz。'],
                       check=True)


def run():
    rows = load_ledger()
    parts = sorted({r['part'] for r in rows})
    ensure_release(len(parts))
    for i in parts:
        ok = OUT / 'verified' / f'part{i:02d}.json'
        if ok.exists():
            continue
        t0 = time.time()
        sub = [r for r in rows if r['part'] == i]
        zp = WORK / part_name(i)
        if not zp.exists():
            zp = build(i, sub)
        zsha, zsize = sha(zp), zp.stat().st_size
        t1 = time.time()
        assets = remote_assets() or {}
        if part_name(i) not in assets:
            subprocess.run(['gh', 'release', 'upload', TAG, str(zp), '-R', REPO], check=True)
            assets = remote_assets() or {}
        a = assets.get(part_name(i))
        if not a or a.get('size') != zsize or a.get('digest') != f'sha256:{zsha}':
            raise SystemExit(f'remote mismatch part {i}: {a and (a.get("size"), a.get("digest"))} vs {zsize} {zsha}')
        save(ok, dict(part=i, zip=part_name(i), zip_sha256=zsha, zip_bytes=zsize, files=len(sub),
                      raw_bytes=sum(r['size'] for r in sub), remote_digest=a['digest'], remote_id=a['id'],
                      build_s=round(t1 - t0, 1), upload_s=round(time.time() - t1, 1),
                      verified=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())))
        zp.unlink()
        print(f'part {i}/{len(parts)} ok zip {zsize/1e9:.2f}GB build {t1-t0:.0f}s upload {time.time()-t1:.0f}s', flush=True)
    status()


def status():
    rows = load_ledger()
    parts = sorted({r['part'] for r in rows})
    done = [i for i in parts if (OUT / 'verified' / f'part{i:02d}.json').exists()]
    print(f'verified {len(done)}/{len(parts)} parts')
    return len(done) == len(parts)


if __name__ == '__main__':
    {'plan': plan, 'run': run, 'status': status}[sys.argv[1]]()
