"""Rcap残10戦の不変条件。ML import前に呼ぶ。"""
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent


def read(path):return json.loads(Path(path).read_bytes())
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024**2),b''):h.update(chunk)
    return h.hexdigest()
def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_name(path.name+'.saving')
    temp.write_text(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n');temp.replace(path)


def native_only():
    if sys.platform!='linux' or sys.version_info[:2]!=(3,10) or not Path('/kaggle/input').is_dir():raise RuntimeError('Kaggle Linux Python3.10 only; no local native/ML execution')


def verify_build(root=HERE):
    root=Path(root);manifest=read(root/'build_manifest.json')
    for name,pin in manifest['files'].items():
        path=root/name
        if path.is_symlink() or not path.is_file() or sha(path)!=pin:raise ValueError('implementation changed: '+name)
    if {p.name for p in (root/'build/runtime').iterdir() if p.is_file()}!=set(manifest['runtime_files']):raise ValueError('runtime file set differs')
    return read(root/'plan.json')


def validate_card(card,plan):
    if card not in plan['cards'] or card['variant'] not in ('F','Rcap') or card['opponent']!='B26' or card['seed'] not in (26400000,26400001,26400002) or card['color'] not in ('Red','Blue') or (card['seed'],card['color'])==(26400000,'Red'):raise ValueError('unbound remaining diagnostic card')


def verify_worker_inputs(dest,card_path,spec_path):
    native_only();spec=read(spec_path);card=read(card_path);root=Path(spec['implementation_root']);plan=verify_build(root);validate_card(card,plan)
    if spec['plan_sha256']!=sha(root/'plan.json') or Path(dest).resolve()!=Path(card_path).resolve().parent:raise ValueError('worker binding differs')
    if not 0<spec['match_output_cap_bytes']<=plan['per_match_cap_bytes']:raise ValueError('match cap changed')
    for name,pin in plan['base_files'].items():
        if sha(Path(spec['base_repo'])/name)!=pin:raise ValueError('base source changed: '+name)
    for name in ('src','Agents','H4','validate.py','common'):
        if (Path.cwd()/name).resolve()!=(Path(spec['base_repo'])/name).resolve():raise ValueError('source projection differs')
    binding=read(root/'binding.json')
    if spec['projection']!={'PoolFocal':plan['variants'][card['variant']],'PoolOpponent':binding['packages']['B26']['members']}:raise ValueError('package members differ')
    return plan
