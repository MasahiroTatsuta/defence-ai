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
