"""旧L50 ZIPへ検証済み2ファイルだけを反映する。native/model実行なし。"""
import ast
import shutil
import urllib.request
import zipfile
from common import *


def main():
    original = read(ROOT/'experiments/2026-10-12_v110-baseline-resume/campaign.json')
    path = ROOT/'submissions/learner50_20261014_candidate.zip'
    desktop = Path('/Users/masahiro/Desktop')/path.name
    old = ROOT/'submissions'/original['zip_name']
    assert sha(old) == original['zip_sha256']
    for name, digest in original['variants_sha256'].items():
        assert sha(HERE/name) == digest
    with zipfile.ZipFile(old) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == len(set(archive.namelist())) == 12
        files = {name: archive.read(name) for name in archive.namelist()}
    assert {n: hashlib.sha256(b).hexdigest() for n,b in files.items()} == original['agent_files']
    files['__init__.py'] = (HERE/'candidate_agent.py').read_bytes()
    files['static_mask.py'] = (HERE/'static_mask.py').read_bytes()
    assert len(files) == 13
    for name, data in files.items():
        assert name == Path(name).name
        if name.endswith('.py'):
            ast.parse(data, filename=name)
        elif name.endswith('.json'):
            assert isinstance(json.loads(data), dict)
    assert files['config.json'] == files['agent_config.json']
    weight_hash = hashlib.sha256(files['model.pth']).hexdigest()
    assert json.loads(files['checkpoint.json'])['sha256'] == weight_hash
    functions = {n.name for n in ast.parse(files['__init__.py']).body if isinstance(n,ast.FunctionDef)}
    assert {'getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy'} <= functions
    # 指定版の公式ソースを読むだけで、ローカルのTorchはimportしない。
    url = 'https://raw.githubusercontent.com/pytorch/pytorch/v2.7.0/torch/nn/functional.py'
    with urllib.request.urlopen(url, timeout=30) as response:
        public_source = response.read()
    tree = ast.parse(public_source)
    function, = [n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name == '_check_key_padding_mask']
    module = ast.Module(body=[function], type_ignores=[])
    public_ast_hash = hashlib.sha256(ast.dump(module,include_attributes=False).encode()).hexdigest()
    from static_mask import EXPECTED_AST_SHA256
    assert public_ast_hash == EXPECTED_AST_SHA256
    assert not path.exists() and not desktop.exists(), '既存候補を上書きしません'
    # 圧縮ライブラリ差を避け、固定Inputから同一bytesを再現できる形式にする。
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_STORED) as archive:
        for name in sorted(files):
            info=zipfile.ZipInfo(name,date_time=(2026,10,14,0,0,0))
            info.compress_type=zipfile.ZIP_STORED
            info.create_system=3
            info.external_attr=0o100644 << 16
            archive.writestr(info,files[name])
    shutil.copy2(path,desktop)
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == set(files)
        assert all(archive.read(n) == b for n,b in files.items())
    assert sha(path) == sha(desktop) and path.stat().st_size < 64*1024**2
    save(HERE/'package_verification.json',dict(status='l50_zip_static_verified',
        observed_at=stamp(),zip_path=str(path.relative_to(ROOT)),desktop_path=str(desktop),
        zip_sha256=sha(path),l50_zip_sha256=sha(path),zip_bytes=path.stat().st_size,
        files_sha256={n:hashlib.sha256(b).hexdigest() for n,b in files.items()},
        original_zip_sha256=sha(old),original_files_sha256=original['agent_files'],
        changed_files=['__init__.py'],added_files=['static_mask.py'],unchanged_files=sorted(set(original['agent_files'])-{'__init__.py'}),
        weight_sha256=weight_hash,desktop_sha_equal=True,l50_zip_validation_matches=4,
        torch_public_source_url=url,torch_public_source_sha256=hashlib.sha256(public_source).hexdigest(),
        torch_internal_ast_sha256=public_ast_hash,official_source_ast_matches_verified_runtime=True,
        native_execution=False,model_loading=False,submission_zip_offline_verified=False,
        performance_matches_added=0,submitted=False,public_server_verified=False))
    print('Created static-verified L50 ZIP:',path.name,path.stat().st_size,'bytes',sha(path))


if __name__ == '__main__':
    main()
