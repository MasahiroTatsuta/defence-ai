"""空き枠の確認の一覧の写し（実行dirの live/prepost/<job>_<serial>_<HHMMSS>/slots/）を、内容を変えずに tar.xz へまとめる（2026-12-06 追加）。

背景：controller は未起動の job があるあいだ30秒ごとに自分の kernel の一覧（約12ページ、1回 約0.9MB）を取り、その写しを live/prepost/ に残す。
POST した回の写しは attempt dir（runs/<job>/job01/slots）へ移されるので、live/prepost/ に残るのは「枠が無い」「一覧が失敗した」回の写しだけ。
一覧を取る controller 1つで1時間に約108MB増え、起動前の空き容量の確認（12GiB）を数時間で下回るため、まとめて圧縮する（xz で約1/190）。

- 対象：live/prepost/ の直下の写しのdirのうち、dir と中のファイルの最新の更新時刻が --age 分（既定15分）以上前のもの（書き終わったもの）。
- 書き出し：live/prepost_archive/prepost_<UTC>.tar.xz（tar の中の名前は prepost/<写し>/...）、
  その一覧 prepost_<UTC>.manifest.txt（「相対パス<TAB>bytes<TAB>SHA-256」を並べたもの）と台帳 prepost_<UTC>.json
  （写しの数・ファイルの数・元の合計bytes・manifest と archive の SHA-256）。
- 確かめ方：archive を読み直し、まとめた全ファイルが同じ名前・同じ bytes 数・同じ SHA-256 で入っていること、dir も全部入っていることを確かめてから、元の写しのdirを消す。
  1つでも合わなければ archive を消して止まる（元は残す）。live/ は Git の対象外（手元の記録）。
使い方：python3 -B tools/compact_prepost.py [--age 15] <実行dir> ...（各実行dirについて1回まとめる）
"""
import argparse
import hashlib
import json
import lzma
import os
import shutil
import sys
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def newest_mtime(path):
    newest = path.stat().st_mtime
    for dirpath, dirnames, filenames in os.walk(path):
        for n in dirnames + filenames:
            try:
                newest = max(newest, (Path(dirpath) / n).stat().st_mtime)
            except FileNotFoundError:
                return None   # 書き換え中
    return newest


def save_json(path, value):
    tmp = path.with_name(path.name + '.saving')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n')
    tmp.replace(path)


def compact(run_dir, age_minutes):
    live = run_dir / 'live'
    prepost = live / 'prepost'
    if not prepost.is_dir():
        return dict(run_dir=str(run_dir), status='no prepost dir')
    cutoff = time.time() - age_minutes * 60
    chosen = []
    for d in sorted(prepost.iterdir()):
        if not d.is_dir():
            continue
        m = newest_mtime(d)
        if m is not None and m < cutoff:
            chosen.append(d)
    if not chosen:
        return dict(run_dir=str(run_dir), status='nothing old enough')
    files = []
    for d in chosen:
        for dirpath, dirnames, filenames in os.walk(d):
            dirnames.sort()
            for n in sorted(filenames):
                p = Path(dirpath) / n
                b = p.read_bytes()
                files.append((p.relative_to(live).as_posix(), len(b), sha_bytes(b)))
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out_dir = live / 'prepost_archive'
    out_dir.mkdir(exist_ok=True)
    archive = out_dir / ('prepost_%s.tar.xz' % stamp)
    manifest = out_dir / ('prepost_%s.manifest.txt' % stamp)
    ledger = out_dir / ('prepost_%s.json' % stamp)
    assert not archive.exists() and not manifest.exists() and not ledger.exists()
    try:
        record = _write_and_check(run_dir, live, chosen, files, archive, manifest, ledger, age_minutes)
    except BaseException:
        for p in (archive, manifest, ledger):
            if p.exists():
                p.unlink()   # まとめ損ねたときは archive 側を消す（元の写しのdirはまだ消していない）
        raise
    # 照合に通り、台帳を書いた後にだけ、元の写しのdirを消す（ここから先の失敗では archive を消さない）
    for d in chosen:
        shutil.rmtree(d)
    return record


def _write_and_check(run_dir, live, chosen, files, archive, manifest, ledger, age_minutes):
    with tarfile.open(archive, 'w:xz', preset=6) as tar:
        for d in chosen:
            tar.add(d, arcname=d.relative_to(live).as_posix(), recursive=True)
    # 読み直して照合する
    want = {path: (size, digest) for path, size, digest in files}
    want_dirs = set()
    for d in chosen:
        for dirpath, dirnames, filenames in os.walk(d):
            want_dirs.add(Path(dirpath).relative_to(live).as_posix())
    got_files, got_dirs = {}, set()
    with tarfile.open(archive, 'r:xz') as tar:
        for member in tar:
            if member.isdir():
                got_dirs.add(member.name)
            elif member.isfile():
                b = tar.extractfile(member).read()
                got_files[member.name] = (len(b), sha_bytes(b))
            else:
                got_files[member.name] = ('unexpected member type', member.type)
    if got_files != want or got_dirs != want_dirs:
        archive.unlink()
        raise SystemExit('archive check failed for %s; originals kept' % run_dir)
    manifest.write_text(''.join('%s\t%d\t%s\n' % f for f in files))
    total = sum(f[1] for f in files)
    try:
        label = str(run_dir.relative_to(ROOT))
    except ValueError:
        label = str(run_dir)
    record = dict(status='compacted_and_verified', run_dir=label, at=datetime.now(timezone.utc).isoformat(),
                  age_minutes=age_minutes, snapshot_dirs=len(chosen), first=chosen[0].name, last=chosen[-1].name, dirs_in_archive=len(want_dirs),
                  files=len(files), original_bytes=total, archive=archive.name, archive_bytes=archive.stat().st_size,
                  archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(), manifest=manifest.name,
                  manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
                  check='every file re-read from the archive with the same name, bytes and SHA-256; every directory present')
    save_json(ledger, record)
    return record


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--age', type=float, default=15.0)
    ap.add_argument('run_dirs', nargs='+')
    args = ap.parse_args()
    before = shutil.disk_usage(ROOT).free
    for r in args.run_dirs:
        run_dir = Path(r).resolve()
        rec = compact(run_dir, args.age)
        print(json.dumps({k: rec.get(k) for k in ('run_dir', 'status', 'snapshot_dirs', 'files', 'original_bytes', 'archive_bytes')}, ensure_ascii=False), flush=True)
    after = shutil.disk_usage(ROOT).free
    print('free %.3f GiB -> %.3f GiB' % (before / 1024 ** 3, after / 1024 ** 3), flush=True)


if __name__ == '__main__':
    main()
