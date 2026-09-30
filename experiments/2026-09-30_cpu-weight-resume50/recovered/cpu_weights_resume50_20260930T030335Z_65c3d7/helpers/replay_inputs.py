"""既存81戦を変更せず、参照する13カードの原本をSHAで固定してコピーする。"""
import hashlib
import json
from pathlib import Path
import shutil
from artifacts import find_inputs


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def prepare_references(root,out,spec):
    candidates=[p.parent for p in find_inputs(root,'summary.json')
        if p.parent.name==spec['source_run'] and sha(p)==spec['source_summary_sha256']]
    assert len(candidates)==1, '指定保存版の参照Outputが一意に見つかりません'
    source=candidates[0]
    for name,h in spec['reference_files'].items():
        assert sha(source/name)==h, ('参照OutputのSHA不一致',name)
    target=Path(out)/'references';target.mkdir()
    for name in spec['reference_files']:
        dest=target/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/name,dest)
        assert sha(dest)==spec['reference_files'][name],name
    (Path(out)/'reference_input.json').write_text(json.dumps(dict(source=str(source),
        run_id=spec['source_run'],files=len(spec['reference_files'])),indent=2)+'\n')
    return target
