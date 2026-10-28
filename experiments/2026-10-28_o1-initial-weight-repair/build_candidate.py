"""投入済みInputを保持し、4設定のR0初期参照と起動前検査だけを修正。POSTなし。"""
import ast,hashlib,json,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
BASE=ROOT/'experiments/2026-10-28_o1-gpu-first'
sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import install_bundle,build_bundle,verify_bundle
from kaggle_nb.o1_initial_binding import bind_initial_weight

def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    if (HERE/'source_reference.json').exists():raise FileExistsError('旧候補を上書きしない')
    ref=json.loads((BASE/'source_reference.json').read_bytes())
    with tempfile.TemporaryDirectory(prefix='o1_initial_repair_') as tmp:
        path=Path(tmp);src=path/'src'
        install_bundle(BASE/'bundles/o1_learning_sources.zip',ref,src,path/'receipt.json')
        names=[]
        for mode in ('smoke','main'):
            for arm in ('Ctrain','O1'):
                name=f'{mode}/{arm}/config.json';p=src/name;original=json.loads(p.read_bytes())
                changed=bind_initial_weight(original)
                expected=json.loads(p.read_bytes());expected['policy_config']['Learner']['initial_weight']='{RUNTIME}/initial/model.pth'
                assert changed==expected;p.chmod(0o600);save(p,changed);names.append(name)
        p=src/'run_native.py';text=p.read_text()
        anchor='        cfg = read(folder / "config.json")'
        assert text.count(anchor)==1
        text=text.replace(anchor,anchor+'\n        from o1_initial_binding import validate_initial_binding\n        validate_initial_binding(cfg, str(runtime / "initial/model.pth"))')
        p.chmod(0o600);p.write_text(text);names.append('run_native.py')
        helper=src/'helpers/o1_initial_binding.py';helper.write_bytes((ROOT/'kaggle_nb/o1_initial_binding.py').read_bytes())
        files={str(p.relative_to(src)):p for p in src.rglob('*') if p.is_file()}
        for name,p in files.items():
            if name.endswith('.py'):ast.parse(p.read_text(),feature_version=(3,10))
        new=build_bundle(files,HERE/'bundles/o1_learning_sources.zip');verify_bundle(HERE/'bundles/o1_learning_sources.zip',new)
    changed=sorted(n for n in ref['files'] if ref['files'][n]!=new['files'][n])
    assert changed==sorted(names)
    save(HERE/'source_reference.json',new)
    save(HERE/'candidate.json',dict(status='prepared_not_published_native_pending',members=len(new['files']),
        changed=changed,added=['helpers/o1_initial_binding.py'],unchanged_previous_members=len(ref['files'])-len(changed),
        source_reference_sha256=sha(HERE/'source_reference.json'),new_posts=0,launch_ready=False,
        gpu_budget_blocks_retry=True,host_promotion_checks_required=True))
    print('101 members; 4 Learner initial_weight paths + runtime guard fixed; native pending, POST 0')
if __name__=='__main__':main()
