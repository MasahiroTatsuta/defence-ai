"""最初の保存版回収合格後だけ残りの固定1対を解除。新規通信なし。"""
from pathlib import Path
from pool_data import read,save,sha
from recover import verify_api

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def release():
    spec=read(HERE/'campaign.json');first,second=spec['jobs']
    saved=read(HERE/'job01/recovery_report.json')
    checked=verify_api(HERE/'job01/recovered',first,spec,ROOT/first['notebook'])
    if saved!=checked: raise ValueError('recovery report changed')
    path=ROOT/second['notebook'];nb=read(path)
    _,rest=nb['cells'][0]['source'].split('\n',1)
    nb['cells'][0]['source']='RECOVERY_GATES = '+repr({'1':saved})+'\n'+rest
    save(path,nb);save(HERE/'job02_release.json',dict(notebook_sha256=sha(path),gate=saved))
    print('残1対を解除。Inputへ追加:',saved['kernel_ref'],'v1')


if __name__=='__main__': release()
