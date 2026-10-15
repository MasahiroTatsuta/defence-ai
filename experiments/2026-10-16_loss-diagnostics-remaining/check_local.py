"""後続解除の欠損・コード差替え・二重POSTをstdlibだけで拒否する検査。"""
import copy
import tempfile
from pathlib import Path
from unittest.mock import patch
import run


def rejects(fn):
    try:fn()
    except (AssertionError,FileExistsError):return
    raise AssertionError('invalid input accepted')


spec,_=run.pilot.pins();job=spec['jobs'][1]
nb=run.read(run.ROOT/job['notebook'])
gates={'1':{'status':'fixture'}}
released=copy.deepcopy(nb)
released['cells'][0]['source']='RECOVERY_GATES = '+repr(gates)+'\n'+nb['cells'][0]['source'].split('\n',1)[1]
run.notebook_contract(released,job,spec,gates)
rejects(lambda:run.notebook_contract(nb,job,spec,gates))
rejects(lambda:run.notebook_contract(released,job,spec,{}))
print('PASS prerequisite gate required')
for index in range(4):
    altered=copy.deepcopy(released)
    altered['cells'][index]['source']+='\n# modified after release\n'
    rejects(lambda:run.notebook_contract(altered,job,spec,gates))
altered=copy.deepcopy(released)
altered['cells'][0]['source']=altered['cells'][0]['source'].replace('26101501','26101502')
rejects(lambda:run.notebook_contract(altered,job,spec,gates))
print('PASS source/card/seed changes rejected')
with tempfile.TemporaryDirectory() as d:
    dest=Path(d)/'job02';dest.mkdir()
    (dest/'execution.json').write_text('{}')
    (dest/'post_once.lock').write_text('acceptance unknown')
    with patch.object(run,'HERE',Path(d)),patch.object(run,'pins',return_value=({}, {}, {})),patch.object(run,'committed'),patch.object(run,'token') as credential:
        rejects(lambda:run.push(2))
        credential.assert_not_called()
print('PASS actual push rejects uncertain prior POST before credential/network')
assert run.phase_deadline()>__import__('time').time()+3900
print('PASS original 24 hour phase deadline has remaining budget')
