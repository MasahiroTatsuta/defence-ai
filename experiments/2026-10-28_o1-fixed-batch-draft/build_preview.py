"""修正済み環境検査Inputから固定batch検査v2候補を新規構築。公開・POSTしない。"""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OLD=ROOT/'experiments/2026-10-28_o1-through-zip'
BASE=ROOT/'experiments/2026-10-28_o1-gpu-path-repair'
sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import install_bundle,build_bundle,verify_bundle


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def main():
    if (HERE/'source_reference.json').exists():
        raise FileExistsError('既存候補を上書きしない。新revisionを作ること')
    reference=json.loads((BASE/'source_reference.json').read_bytes())
    replacements=['gpu_verify.py','terminal_batch.py','run_native.py']
    with tempfile.TemporaryDirectory(prefix='o1_fixed_batch_preview_') as tmp:
        path=Path(tmp)
        install_bundle(BASE/'bundles/o1_learning_sources.zip',reference,path/'base',path/'receipt.json')
        files={name:path/'base'/name for name in reference['files']}
        files.update({name:OLD/name for name in replacements})
        new=build_bundle(files,HERE/'bundles/o1_learning_sources.zip')
        verify_bundle(HERE/'bundles/o1_learning_sources.zip',new)
        for name in new['files']:
            if name.endswith('.py'):
                ast.parse(files[name].read_text(),feature_version=(3,10))
    changed=sorted(n for n in reference['files'] if new['files'][n]!=reference['files'][n])
    assert changed==sorted(replacements) and set(new['files'])==set(reference['files'])
    save(HERE/'source_reference.json',new)
    sys.path.insert(0,str(OLD))
    spec=importlib.util.spec_from_file_location('fixed_batch_notebook_builder',OLD/'build.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.HERE=HERE
    for kind in ('sources','smoke','main'):
        module.notebook(kind,HERE/'notebook_previews'/kind,
            dict(mode=kind,run_name='unallocated_preview',lease_seconds=2808 if kind=='smoke' else 25200))
        nb=json.loads((HERE/'notebook_previews'/kind/'notebook.ipynb').read_text())
        assert len(nb['cells'])==4
        for cell in nb['cells']:ast.parse(cell['source'],feature_version=(3,10))
    save(HERE/'preview.json',dict(status='prepared_not_published',members=len(new['files']),
        changed=changed,unchanged_previous_members=len(reference['files'])-len(changed),
        added=[],base_reference_sha256=sha(BASE/'source_reference.json'),
        source_reference_sha256=sha(HERE/'source_reference.json'),
        archive_sha256=sha(HERE/'bundles/o1_learning_sources.zip'),
        parsed_notebook_cells=12,new_posts=0,native_checked=False,launch_ready=False,
        stop_preserved=(OLD/'STOP_NEW_POSTS.json').exists(),
        host_sources={str(p.relative_to(ROOT)):sha(p) for p in
            [OLD/'launch.py',OLD/'build.py',OLD/'checks.py',OLD/'prepare.py',
             ROOT/'kaggle_nb/gpu_reservation.py',ROOT/'kaggle_nb/gpu_environment_check.py',
             ROOT/'kaggle_nb/environment_manifests.py']}))
    print('100 members; 97 unchanged from repaired Input; 12 cells parsed; POST 0')


if __name__=='__main__':main()
