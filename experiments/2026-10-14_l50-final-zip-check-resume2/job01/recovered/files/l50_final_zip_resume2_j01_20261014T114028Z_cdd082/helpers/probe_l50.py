"""Kaggle別processで実ZIPの4関数を呼ぶ。step/NN warmupなし。"""
import importlib
import json
from pathlib import Path
import sys
from artifacts import sha, read


def main():
    assert sys.version_info[:2] == (3,10)
    root, output = map(Path,sys.argv[1:])
    spec=read(root/'campaign.json')
    package=root/'work/eval/FinalL50'
    zip_path=root/'submission'/spec['l50_zip_name']
    assert sha(zip_path) == spec['l50_zip_sha256']
    args=read(package/'args.json')
    module=importlib.import_module('FinalL50')
    assert Path(module.__file__) == package/'__init__.py'
    required=['getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy']
    assert all(callable(getattr(module,k)) for k in required)
    agent=module.getUserAgentClass(args)
    config=module.getUserAgentModelConfig(args)
    single=module.isUserAgentSingleAsset(args)
    policy=module.getUserPolicy(args)
    assert single is True and config == read(package/'agent_config.json') == read(package/'config.json')
    assert agent.__module__+'.'+agent.__qualname__ == 'FinalL50.R8ContestPyAgentSample01.R8ContestPyAgentSample01'
    assert type(policy).__module__+'.'+type(policy).__qualname__ == 'FinalL50.CpuPolicy'
    policy.reset()
    scope=policy._static_mask_scope
    assert scope.source_sha256 == spec['torch_internal_ast_sha256']
    assert scope.entries == scope.exits == scope.static_calls == 0
    files={n:sha(package/n) for n in spec['l50_files']}
    assert files == spec['l50_files']
    assert {p.name for p in package.iterdir() if p.is_file()} == set(files)
    report=dict(status='passed',python_version=list(sys.version_info[:3]),python_executable=sys.executable,
        module_file=str(Path(module.__file__).relative_to(root)),files_sha256=files,
        zip_sha256=sha(zip_path),zip_name=zip_path.name,zip_bytes=zip_path.stat().st_size,
        called_functions=required,is_single_asset=single,agent_class=agent.__module__+'.'+agent.__qualname__,
        policy_class=type(policy).__module__+'.'+type(policy).__qualname__,model_config=config,reset_called=True,
        static_mask_source_sha256=scope.source_sha256,weight_sha256=files['model.pth'],
        model_warmup=False,policy_step_called=False)
    output.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")


if __name__ == '__main__':
    main()
