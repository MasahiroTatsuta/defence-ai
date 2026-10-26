"""実際に呼ばれた必須Agent設定関数を副作用なしで記録。追加forwardなし。"""
from pathlib import Path
import copy
from evidence import encoded,read,save,sha


def install(module,label,dest,expected,package):
    path=Path(package)/'agent_config.json'
    if sha(path)!=expected['agent_config.json']:raise ValueError('actual Agent config file differs')
    configured=read(path);original=module.getUserAgentModelConfig;calls=[]
    def observed(*args,**kwargs):
        value=original(*args,**kwargs)
        if encoded(value)!=encoded(configured):raise ValueError('actual getUserAgentModelConfig returned different settings')
        calls.append(dict(call=len(calls)+1,returned_configuration=copy.deepcopy(value)))
        save(Path(dest)/(label+'_config_probe.json'),dict(package=label,config_file_sha256=sha(path),module_file=str(module.__file__),calls=calls,extra_forward_calls=0))
        return value
    module.getUserAgentModelConfig=observed
    import ast
    tree=ast.parse((Path(package)/'__init__.py').read_text())
    method=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='getUserPolicy')
    call,=[n for n in ast.walk(method) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='CpuPolicy']
    expected_mode=ast.literal_eval(call.args[-1])
    if type(expected_mode) is not bool:raise ValueError('unbound inference mode')
    original_policy=module.getUserPolicy
    def observed_policy(*args,**kwargs):
        result=original_policy(*args,**kwargs)
        if result.isDeterministic is not expected_mode:raise ValueError('actual policy sampling mode differs')
        save(Path(dest)/(label+'_policy_probe.json'),dict(package=label,module_sha256=sha(Path(package)/'__init__.py'),
             actual_isDeterministic=result.isDeterministic,expected_isDeterministic=expected_mode,
             factory_called_once=True,extra_forward_calls=0,extra_sampling_calls=0))
        return result
    module.getUserPolicy=observed_policy
