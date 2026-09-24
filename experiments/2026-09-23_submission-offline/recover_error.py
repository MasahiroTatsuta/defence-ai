"""defence-ai4保存版1の停止原本を照合して保存。修正版の成功とは扱わない。"""
import ast
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASELINE = '370a53c'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def codes(notebook):
    return [ast.dump(ast.parse(''.join(c['source']))) for c in notebook['cells'] if c['cell_type'] == 'code']


def main(source, listing):
    raw, = (source/'files').glob('submission_bundle_*')
    meta, summary = read(source/'kernel-metadata.json'), read(raw/'summary.json')
    assert meta['ref'] == 'masahirotatsuta/defence-ai4' and meta['currentVersionNumber'] == 1
    assert not meta['enableGpu'] and meta['enableInternet']
    assert summary['status'] == 'failed' and summary['matches'] == []
    assert 'environment.log' in summary['reason']
    baseline = json.loads(subprocess.check_output(['git', 'show',
        BASELINE+':kaggle_nb/notebooks/submission_runtime_prepare.ipynb'], cwd=ROOT))
    notebook = read(source/'defence-ai4.ipynb')
    assert codes(notebook) == codes(baseline)
    first = next(c for c in notebook['cells'] if c['cell_type'] == 'code')
    values = {}
    for node in ast.parse(''.join(first['source'])).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in ('SPEC', 'HELPER_FILES'):
                    values[target.id] = ast.literal_eval(node.value)
    spec = values['SPEC']
    for name, data in values['HELPER_FILES'].items():
        assert (raw/'helpers'/name).read_bytes() == data.encode(), name
    for name, expected in spec['base_files'].items():
        assert sha(raw/'payload'/name) == expected, name
    for name, expected in spec['agent_files'].items():
        assert sha(raw/'payload/eval/SubmissionAgent'/name) == expected, name
    zip_path = raw/spec['zip_name']
    assert sha(zip_path) == summary['zip_sha256'] == spec['zip_sha256']
    assert zip_path.read_bytes() == (ROOT/'submissions'/spec['zip_name']).read_bytes()
    available = {f['fileName'] for f in read(listing)['files'] if '/__pycache__/' not in f['fileName']}
    originals = [p for p in raw.rglob('*') if p.is_file()]
    assert {raw.name+'/'+str(p.relative_to(raw)) for p in originals} == available
    error = (raw/'environment.log').read_text()
    assert 'import lightgbm' in error and 'matplotlib_inline.backend_inline' in error and 'ValueError: Key backend:' in error
    assert not (raw/'environment.json').exists() and not (raw/'submission_runtime_bundle').exists()
    extras = ['defence-ai4.ipynb', 'kernel-metadata.json', 'kernel-log.json', 'kernel-log.txt']
    for p in originals+[source/n for n in extras]:
        assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}', p.read_bytes()), p.name
    out = HERE/'recovered'/raw.name
    out.mkdir(parents=True)
    # ZIPは既存submissionsの同一bytesを参照。重みは通常どおりGit対象外。
    for path in originals:
        if path == zip_path:
            continue
        dest = out/path.relative_to(raw)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)
    for name in extras:
        shutil.copy2(source/name, out/name)
    record = dict(retrieved_on='2026-09-23', kernel=meta['ref'], kaggle_version=1, run=raw.name,
        status='failed', stage='cell3/check_runtime/lightgbm import', matches=0,
        cause='MPLBACKEND=module://matplotlib_inline.backend_inline inherited from notebook host is invalid in the venv',
        original_output_files=len(originals), archived_output_files=len(originals)-1, extra_files=len(extras),
        zip_reference='submissions/'+spec['zip_name'], zip_sha256=spec['zip_sha256'],
        checks=['executed Notebook AST matched preparation commit '+BASELINE,
                'all API-listed outputs recovered; signed URL list retained only in /tmp',
                'all helper/base/agent/checkpoint hashes and exact ZIP bytes matched',
                'environment check stopped at LightGBM import before tensor operations and policy checks; no bundle or matches'],
        sha256={str(p.relative_to(out)): sha(p) for p in sorted(out.rglob('*')) if p.is_file()})
    (out/'recovery.json').write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({k: v for k, v in record.items() if k != 'sha256'}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
