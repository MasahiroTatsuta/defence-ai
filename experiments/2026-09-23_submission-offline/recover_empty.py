"""defence-ai5保存版1: 初期セルだけの保存を回収し、未実行として記録する。"""
import ast
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def main(source, listing):
    meta = read(source/'kernel-metadata.json')
    notebook = read(source/'defence-ai5.ipynb')
    assert meta['ref'] == 'masahirotatsuta/defence-ai5' and meta['currentVersionNumber'] == 1
    assert meta['enableGpu'] is False and meta['enableInternet'] is False
    assert meta['kernelDataSources'] == ['masahirotatsuta/defence-ai4'] and meta['datasetDataSources'] == []
    assert read(listing)['files'] == []
    assert len(notebook['cells']) == 1 and notebook['cells'][0]['cell_type'] == 'code'
    code = ''.join(notebook['cells'][0]['source'])
    tree = ast.parse(code)
    assert [type(node).__name__ for node in tree.body] == ['Import', 'Import', 'Import', 'For', 'Import']
    assert [node.names[0].name for node in tree.body[:3]] == ['numpy', 'pandas', 'os']
    assert ast.unparse(tree.body[3].iter) == "os.walk('/kaggle/input')"
    assert tree.body[4].names[0].name == 'kagglehub'
    assert 'submission_offline_' not in code and 'validate_instrumented' not in code
    log = (source/'kernel-log.txt').read_text()
    bundle = 'submission_bundle_20260923T083421Z_d67ac3/submission_runtime_bundle/'
    assert bundle+'runtime.tar.gz' in log and bundle+'bundle_manifest.json' in log
    assert 'Traceback (most recent call last)' not in log and 'ZIP検査完走:' not in log
    extras = ['defence-ai5.ipynb', 'kernel-metadata.json', 'kernel-log.json', 'kernel-log.txt']
    for name in extras:
        assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}', (source/name).read_bytes())
    out = HERE/'recovered/defence_ai5_v1_default_notebook'
    out.mkdir(parents=True)
    for name in extras:
        shutil.copy2(source/name, out/name)
    record = dict(retrieved_on='2026-09-24', kernel=meta['ref'], kaggle_version=1,
        status='offline_check_not_started', code_cells=1, expected_code_cells=4,
        output_files=0, matches=0, extra_files=len(extras),
        metadata_cpu=True, metadata_internet_off=True,
        input_bundle_seen_in_log=bundle.rstrip('/'),
        cause='Saved notebook contains only the default input listing cell; offline validation cells are absent.',
        next_action='Import submission_offline_check.ipynb or replace the default cell with all four code cells; save a new version with Run All.',
        checks=['all four notebook/metadata/log originals recovered; API reports zero output files',
                'CPU/Internet Off and defence-ai4 Input confirmed',
                'AST contains only numpy/pandas/os/kagglehub imports and os.walk input listing',
                'log lists expected preparation bundle; no offline run or match result exists'],
        sha256={name: hashlib.sha256((out/name).read_bytes()).hexdigest() for name in extras})
    (out/'recovery.json').write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(record, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
