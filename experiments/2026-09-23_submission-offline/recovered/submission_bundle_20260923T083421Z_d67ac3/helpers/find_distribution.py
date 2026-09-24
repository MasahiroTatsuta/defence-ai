"""Kaggle入力の別名・リンクを辿り、固定Linux wheel一式を内容で選ぶ。"""
import hashlib
import json
import os
from pathlib import Path

def select_distribution(root, expected, report_path):
    root = Path(root)
    report = dict(root=str(root), candidates=[], scan_errors=[], selected=None)
    seen, directories = set(), set()
    def error(exc):
        report['scan_errors'].append(str(exc))
    # Path.rglobはPythonバージョンによりディレクトリのsymlinkを辿らない。
    # 同一実体は一度だけ探索し、別名重複と循環リンクを避ける。
    for directory, subdirs, names in os.walk(root, followlinks=True, onerror=error):
        subdirs.sort()
        try:
            stat = os.stat(directory)
        except OSError as exc:
            error(exc)
            subdirs[:] = []
            continue
        identity = (stat.st_dev, stat.st_ino)
        if identity in seen:
            subdirs[:] = []
            continue
        seen.add(identity)
        if any(n.startswith('asrcaisim1-') and n.endswith('.whl') for n in names):
            directories.add(Path(directory).resolve())
    valid = []
    for directory in sorted(directories, key=lambda p: ('linux' not in p.parts, str(p))):
        item = dict(path=str(directory), missing=[], mismatched=[], read_errors=[])
        if not (directory/'requirements.txt').is_file():
            item['missing'].append('requirements.txt')
        for name, digest in expected.items():
            path = directory/name
            if not path.is_file():
                item['missing'].append(name)
                continue
            try:
                h = hashlib.sha256()
                with path.open('rb') as f:
                    for chunk in iter(lambda: f.read(1024*1024), b''):
                        h.update(chunk)
                if h.hexdigest() != digest:
                    item['mismatched'].append(name)
            except OSError as exc:
                item['read_errors'].append(str(exc))
        item['valid'] = not (item['missing'] or item['mismatched'] or item['read_errors'])
        report['candidates'].append(item)
        if item['valid']:
            valid.append(directory)
    if valid:
        # 複数あっても全9ファイルが同じ固定hashなら同一の配布物。
        report['selected'] = str(valid[0])
        report['identical_valid_copies'] = len(valid)
    Path(report_path).write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print('配布物候補:', len(directories), '固定Linux版と一致:', len(valid), flush=True)
    if not valid:
        if not directories:
            reason = '入力からASRCAISim1のwheelを検出できません。Inputにasrc-simulator-distが追加されているか確認してください。'
        else:
            reason = '検出した配布物に、指定Linux wheel9個が揃いハッシュ一致する候補がありません。'
        raise RuntimeError(f'{reason} 候補と不足/不一致の詳細: {report_path}')
    print('使用する配布物:', valid[0], flush=True)
    return valid[0]
