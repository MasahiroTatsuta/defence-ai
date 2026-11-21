"""9〜10月の実験の生データ（Git対象外のファイル）を月ごとのZIPに分けて非公開GitHub Releaseへ移す。

手順（月 MM ごと）：
  plan MM      対象一覧・SHA・分割・seed索引を experiments/2026-11-21_cold-archive/2026-MM/ に書く（Gitで管理）
  build MM i   分割iのZIPを作業dirに作る（台帳のSHAと照合しながら）
  upload MM i  Release archive-2026-MM へ添付（gh CLI）
  verify MM i  Releaseから取り直し、ZIPのSHA・全memberのSHAを台帳と照合し、合格票を書く
  purge MM i   合格票があり、手元のファイルが台帳と同じSHAのときだけ元ファイルを消す
  run MM       全分割を順に build→upload→verify→purge（途中で失敗したら止まる）
Git管理済みのファイルは触らない。seed索引は過去seed監査（seed_audit.py）の形式で、以後の監査が自動で読む。
"""
import gzip, hashlib, json, os, subprocess, sys, time, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = 'MasahiroTatsuta/defence-ai'
OUT = ROOT / 'experiments/2026-11-21_cold-archive'
WORK = Path(os.environ.get('COLD_ARCHIVE_WORK', '/private/tmp/defence-ai-cold-archive'))
PART_LIMIT = 1_500_000_000  # Releaseの添付は1ファイル2GiB未満
STORED = ('.gz', '.zip', '.pth', '.pt', '.xz', '.bundle', '.whl', '.tar', '.tgz', '.png', '.jpg')
EXTRA = {'10': ['zip_data/simulator_dist_v1.1.0.zip', 'zip_data/simulator_v1.1.0_kaggle_input.zip',
                'zip_data/simulator_v110_kaggle_roundtrip.zip', 'zip_data/pre-v1.1.0-5aeecd6']}
MIN_FREE = 14 * 2**30  # D2等の投入前チェック（12GiB）に余裕を残す

sys.path.insert(0, str(ROOT / 'experiments/2026-11-21_d2-exploration'))
from seed_audit import configured, python_seeds  # noqa: E402


def sha(path, buf=1 << 22):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while chunk := f.read(buf):
            h.update(chunk)
    return h.hexdigest()


def stamp():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + '\n')
    tmp.replace(path)


def git_untracked(month):
    pats = ['experiments/2026-%s-*' % month]
    out = set()
    for extra in ([], ['--ignored']):
        r = subprocess.run(['git', 'ls-files', '-z', '--others', '--exclude-standard', *extra, '--', *pats],
                           cwd=ROOT, capture_output=True, check=True)
        out |= {p for p in r.stdout.decode().split('\0') if p}
    tracked = subprocess.run(['git', 'ls-files', '-z', '--', *pats], cwd=ROOT, capture_output=True, check=True)
    assert not out & set(tracked.stdout.decode().split('\0')), 'tracked file in the archive list'
    for item in EXTRA.get(month, []):
        p = ROOT / item
        files = [p] if p.is_file() else sorted(x for x in p.rglob('*') if x.is_file())
        for f in files:
            rel = str(f.relative_to(ROOT))
            r = subprocess.run(['git', 'ls-files', '--error-unmatch', rel], cwd=ROOT, capture_output=True)
            assert r.returncode != 0, 'tracked: ' + rel
            out.add(rel)
    return sorted(p for p in out if (ROOT / p).is_file() and not (ROOT / p).is_symlink() and '__pycache__' not in p)


def seed_intervals(name, data, emit):
    """seed_audit.py と同じ読み方（JSON/CSV/Python/Notebook、ZIP内、.json.gz）。"""
    import csv, io, re
    try:
        if name.endswith('.json.gz'):
            data = gzip.decompress(data)
            name = name[:-3]
        if name.endswith('.json'):
            if b'seed' in data.lower():
                configured(json.loads(data), emit, 'seed-record' if 'seed' in name.lower() else '')
        elif name.endswith('.csv'):
            text = data.decode('utf-8-sig')
            reader = csv.DictReader(io.StringIO(text))
            if reader.fieldnames and any('seed' in k.lower() for k in reader.fieldnames):
                for row in reader:
                    for k, v in row.items():
                        if k and 'seed' in k.lower() and v and re.fullmatch(r'-?\d+', v):
                            emit(int(v), int(v), 'csv/' + k)
        elif name.endswith('.py'):
            if b'seed' in data.lower():
                python_seeds(data.decode('utf-8-sig'), emit)
        elif name.endswith('.ipynb'):
            for c in json.loads(data).get('cells', []):
                if c.get('cell_type') == 'code':
                    s = c.get('source', '')
                    s = ''.join(s) if isinstance(s, list) else s
                    if 'seed' in s.lower():
                        python_seeds(s, emit)
        elif name.endswith('.zip'):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for n in z.namelist():
                    if n.endswith(('.json', '.csv', '.py', '.ipynb')) and not n.endswith('/'):
                        seed_intervals(name + '!' + n, z.read(n), emit)
        return None
    except (ValueError, TypeError, UnicodeError, RecursionError, zipfile.BadZipFile, EOFError, OSError) as exc:
        return type(exc).__name__


def plan(month):
    d = OUT / ('2026-' + month)
    assert not (d / 'manifest.json').exists(), 'manifest is immutable once written'
    files, errors, ranges = [], [], {}
    for rel in git_untracked(month):
        p = ROOT / rel
        st = p.stat()
        files.append(dict(path=rel, size=st.st_size, sha256=sha(p), mtime=int(st.st_mtime)))
        if rel.endswith(('.json', '.csv', '.py', '.ipynb', '.zip', '.json.gz')):
            seen = set()
            err = seed_intervals(rel, p.read_bytes(), lambda a, b, where: seen.add((a, b)))
            if err:
                errors.append(dict(file=rel, error=err))
            for i, (a, b) in enumerate(sorted(seen)):
                ranges['%s#%d' % (rel, i)] = [a, b]
    # 大きいファイルは byte範囲の断片（member名 path.pieceNN）に分け、断片ごとに1分割を使う
    entries = []
    for f in files:
        if f['size'] < PART_LIMIT:
            entries.append(f)
            continue
        with open(ROOT / f['path'], 'rb') as fh:
            for k, off in enumerate(range(0, f['size'], PART_LIMIT)):
                data = fh.read(PART_LIMIT)
                entries.append(dict(path=f['path'], member='%s.piece%02d' % (f['path'], k), offset=off, size=len(data),
                                    sha256=hashlib.sha256(data).hexdigest(), whole_sha256=f['sha256'], whole_size=f['size'],
                                    mtime=f['mtime']))
                del data
    parts, cur, size = [], [], 0
    for f in entries:
        if cur and size + f['size'] > PART_LIMIT:
            parts.append(cur)
            cur, size = [], 0
        cur.append(f)
        size += f['size']
    if cur:
        parts.append(cur)
    manifest = dict(created=stamp(), month='2026-' + month, repo=REPO, release='archive-2026-' + month,
                    files=len(files), bytes=sum(f['size'] for f in files),
                    parts=[dict(index=i, asset='defence-ai_2026-%s_part%02d.zip' % (month, i),
                                files=ps, bytes=sum(f['size'] for f in ps))
                           for i, ps in enumerate(parts)],
                    note='Git対象外の生データ。Gitで管理しているファイルは含まない。')
    save(d / 'manifest.json', manifest)
    # seed_audit.py は名前に seed を含むJSONの "ranges" の [a,b] を記録済みseedとして読む
    save(d / 'archived_seed_index.json', dict(
        created=stamp(), month='2026-' + month, manifest_sha256=sha(d / 'manifest.json'),
        ranges=ranges, parse_errors=errors,
        note='消したファイルに記録されていた設定seedの範囲。以後のseed監査はこのファイルを読んで衝突を避ける。'))
    print(dict(month=month, files=len(files), bytes=manifest['bytes'], parts=len(parts), seed_ranges=len(ranges), parse_errors=len(errors)))


def manifest(month):
    return json.loads((OUT / ('2026-' + month) / 'manifest.json').read_text())


def part(month, i):
    return manifest(month)['parts'][int(i)]


def free():
    s = os.statvfs(str(ROOT))
    return s.f_bavail * s.f_frsize


def build(month, i):
    p = part(month, i)
    need = p['bytes'] * 2 + MIN_FREE
    assert free() > need, 'free space %d < %d' % (free(), need)
    WORK.mkdir(parents=True, exist_ok=True)
    dest = WORK / p['asset']
    tmp = dest.with_suffix('.zip.tmp')
    with zipfile.ZipFile(tmp, 'w', allowZip64=True) as z:
        for f in p['files']:
            src = ROOT / f['path']
            if 'member' in f:
                with open(src, 'rb') as fh:
                    fh.seek(f['offset'])
                    data = fh.read(f['size'])
                assert hashlib.sha256(data).hexdigest() == f['sha256'], 'changed since plan: ' + f['member']
                info = zipfile.ZipInfo(f['member'], date_time=time.localtime(f['mtime'])[:6])
                info.compress_type = zipfile.ZIP_STORED
                with z.open(info, 'w', force_zip64=True) as out:
                    out.write(data)
                del data
                continue
            assert sha(src) == f['sha256'], 'changed since plan: ' + f['path']
            ctype = zipfile.ZIP_STORED if f['path'].endswith(STORED) else zipfile.ZIP_DEFLATED
            z.write(src, f['path'], compress_type=ctype)
    tmp.replace(dest)
    rec = dict(asset=p['asset'], sha256=sha(dest), size=dest.stat().st_size, built=stamp())
    save(WORK / (p['asset'] + '.built.json'), rec)
    print(rec)


def gh(*args, check=True):
    return subprocess.run(['gh', *args, '--repo', REPO], capture_output=True, text=True, check=check)


def upload(month, i):
    m, p = manifest(month), part(month, i)
    built = json.loads((WORK / (p['asset'] + '.built.json')).read_text())
    assert sha(WORK / p['asset']) == built['sha256']
    if gh('release', 'view', m['release'], check=False).returncode != 0:
        gh('release', 'create', m['release'], '--title', 'Cold archive ' + m['month'], '--latest=false',
           '--notes', '9〜10月の実験の生データ（Git対象外）。台帳は experiments/2026-11-21_cold-archive/%s/manifest.json' % m['month'])
    gh('release', 'upload', m['release'], str(WORK / p['asset']), '--clobber')
    print('uploaded', p['asset'])


def verify(month, i):
    m, p = manifest(month), part(month, i)
    built = json.loads((WORK / (p['asset'] + '.built.json')).read_text())
    dl = WORK / 'download'
    dl.mkdir(parents=True, exist_ok=True)
    got = dl / p['asset']
    if got.exists():
        got.unlink()
    gh('release', 'download', m['release'], '--pattern', p['asset'], '--dir', str(dl))
    assert sha(got) == built['sha256'], 'downloaded asset differs'
    want = {f.get('member', f['path']): f for f in p['files']}
    with zipfile.ZipFile(got) as z:
        names = z.namelist()
        assert sorted(names) == sorted(want), 'member list differs'
        for n in names:
            h = hashlib.sha256()
            with z.open(n) as fh:
                while chunk := fh.read(1 << 22):
                    h.update(chunk)
            assert h.hexdigest() == want[n]['sha256'] and z.getinfo(n).file_size == want[n]['size'], n
    got.unlink()
    rec = dict(asset=p['asset'], release=m['release'], asset_sha256=built['sha256'], asset_size=built['size'],
               members=len(names), verified=stamp(), method='GitHub Releaseから取り直し、ZIPのSHAと全memberのSHA・大きさを台帳と照合')
    save(OUT / m['month'] / ('verified_part%02d.json' % int(i)), rec)
    print(rec)


def purge(month, i):
    m, p = manifest(month), part(month, i)
    rec = json.loads((OUT / m['month'] / ('verified_part%02d.json' % int(i))).read_text())
    assert rec['asset'] == p['asset'] and rec['members'] == len(p['files'])
    for f in p['files']:
        src = ROOT / f['path']
        if not src.exists():
            continue
        if 'member' in f:
            # 断片は、そのファイルの全断片の分割が照合済みのときだけ元を消す
            holders = [q['index'] for q in m['parts'] if any(g['path'] == f['path'] for g in q['files'])]
            if not all((OUT / m['month'] / ('verified_part%02d.json' % k)).exists() for k in holders):
                continue
            assert sha(src) == f['whole_sha256'], 'changed since archive: ' + f['path']
        else:
            assert sha(src) == f['sha256'], 'changed since archive: ' + f['path']
        src.unlink()
    for name in (p['asset'], p['asset'] + '.built.json'):
        (WORK / name).unlink(missing_ok=True)
    print('purged part', i, len(p['files']), 'files')


def prune_empty_dirs(month):
    for top in sorted((ROOT / 'experiments').glob('2026-%s-*' % month)) + [ROOT / 'zip_data/pre-v1.1.0-5aeecd6']:
        if not top.exists():
            continue
        for d in sorted((x for x in top.rglob('*') if x.is_dir()), key=lambda x: -len(x.parts)):
            if not any(d.iterdir()):
                d.rmdir()
        if top.name.startswith('pre-v1.1.0') and not any(top.iterdir()):
            top.rmdir()


def run(month):
    for i in range(len(manifest(month)['parts'])):
        if (OUT / ('2026-' + month) / ('verified_part%02d.json' % i)).exists():
            purge(month, i)
            continue
        build(month, i)
        upload(month, i)
        verify(month, i)
        purge(month, i)
    prune_empty_dirs(month)
    print('done', month)


if __name__ == '__main__':
    cmd, *args = sys.argv[1:]
    globals()[cmd](*args)
