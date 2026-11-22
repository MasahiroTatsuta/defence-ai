"""R1の学習データを、Kaggleの非公開Dataset（とGitHub Releaseの退避）用のZIPにまとめる。

- 中身：台帳（index.json.gz）に載った全試合の calls.jsonl.xz を `<実験>/<card_id>/calls.jsonl.xz` として、無圧縮（xzは圧縮済み）で入れる。
  index.json.gz と summary.json は先頭のZIPにも入れる。
- 1つのZIPは1.5GB以下（AGENTS.md：2GB未満、目安1.5GB）。
- 入れる前に、各ファイルのSHAを台帳と照合する。出来たZIPは読み直して、全memberのSHAを台帳と照合する。
- 出力：Git対象外の作業dir（WORK）にZIP、このdirに `pack_manifest.json`（ZIPごとのSHA・大きさ・member一覧）。
"""
import gzip, hashlib, json, sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = Path('/private/tmp/defence-ai-r1-data')
PART_LIMIT = 1_500_000_000


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def locate(index):
    """台帳の各試合の calls.jsonl.xz の場所を、受理済みjobの出力から引き直す"""
    where = {}
    for m in index:
        acc = json.loads((ROOT / 'experiments' / m['experiment'] / 'accepted' / (m['job'] + '.json')).read_text())
        root = Path(acc['output_root']); root = root if root.is_absolute() else ROOT / 'experiments' / m['experiment'] / root
        where[(m['experiment'], m['card']['card_id'])] = root / 'matches' / m['card']['card_id'] / 'calls.jsonl.xz'
    return where


def main():
    index = json.load(gzip.open(HERE / 'index.json.gz', 'rt')); summary = json.loads((HERE / 'summary.json').read_text())
    assert summary['index_sha256'] == sha(HERE / 'index.json.gz') and summary['matches'] == len(index)
    where = locate(index); WORK.mkdir(exist_ok=True)
    assert not any(WORK.glob('r1_data_part*.zip')), 'refuse to overwrite existing parts'
    parts = []; current = None; size = 0
    def open_part():
        nonlocal current, size
        if current: current.close()
        path = WORK / f'r1_data_part{len(parts) + 1:02d}.zip'; parts.append(dict(path=path, members={}))
        current = zipfile.ZipFile(path, 'x', compression=zipfile.ZIP_STORED, allowZip64=True); size = 0
        return current
    z = open_part()
    for name in ('index.json.gz', 'summary.json'):
        z.write(HERE / name, name); parts[-1]['members'][name] = sha(HERE / name); size += (HERE / name).stat().st_size
    for m in index:
        src = where[(m['experiment'], m['card']['card_id'])]; digest = m['files_sha256']['calls.jsonl.xz']
        assert sha(src) == digest, src
        n = src.stat().st_size
        if size + n + 1024 + 1_000_000 > PART_LIMIT:  # 1MBの余白（中央目録の分）
            z = open_part()
        arc = f"{m['experiment']}/{m['card']['card_id']}/calls.jsonl.xz"
        z.write(src, arc); parts[-1]["members"][arc] = digest; size += n + 2 * (110 + len(arc))  # ローカルヘッダと中央目録（zip64の追加欄込み）
    current.close()
    out = []
    for p in parts:
        with zipfile.ZipFile(p['path']) as z:
            names = z.namelist(); assert set(names) == set(p['members']) and len(names) == len(p['members'])
            for n in names:
                h = hashlib.sha256()
                with z.open(n) as f:
                    for b in iter(lambda: f.read(1 << 20), b''):
                        h.update(b)
                assert h.hexdigest() == p['members'][n], n
        b = p['path'].stat().st_size; assert b <= PART_LIMIT
        out.append(dict(name=p['path'].name, bytes=b, sha256=sha(p['path']), members=len(p['members']), members_sha256=p['members']))
        print(p['path'].name, b, len(p['members']), flush=True)
    assert sum(o['members'] for o in out) == len(index) + 2
    manifest = dict(status='packed_and_reread_verified', index_sha256=summary['index_sha256'], matches=len(index), parts=out,
                    part_limit_bytes=PART_LIMIT, work_dir=str(WORK))
    (HERE / 'pack_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps({k: v for k, v in manifest.items() if k != 'parts'}))


if __name__ == '__main__':
    main()
