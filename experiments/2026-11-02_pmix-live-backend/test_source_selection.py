"""旧版成功が後で見つかってもGPU2に固定した497版を選ぶ。"""
import tempfile
from pathlib import Path
import run_source
from common import save
target=run_source.read(run_source.source_dispatcher.SRC/'source_input_reference.json')['archive']['sha256']
with tempfile.TemporaryDirectory() as d:
 old=Path(d)/'old';new=Path(d)/'new';old.mkdir();new.mkdir()
 save(old/'source_gate.json',{'source_archive_sha256':'old','kernel_ref':'old'})
 save(new/'source_gate.json',{'source_archive_sha256':target,'kernel_ref':'497'})
 assert run_source.select_source([{'id':str(old)},{'id':str(new)}])['kernel_ref']=='497'
 assert run_source.select_source([{'id':str(old)}])['kernel_ref']=='old'
 assert run_source.select_source([]) is None
print('Source selection: 497 preferred even if older Source later succeeds')
