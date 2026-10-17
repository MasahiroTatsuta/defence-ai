"""最初3戦のAPI全回収を照合して残15戦のNotebookを解除。"""
from pathlib import Path
from pool_data import read,save,sha
from recover import verify_api
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def release():
    spec=read(HERE/'campaign.json');first=spec['jobs'][0];saved=read(HERE/'job01/recovery_report.json')
    if verify_api(HERE/'job01/recovered',first,spec,ROOT/first['notebook'])!=saved:raise ValueError('first recovery changed')
    for job in spec['jobs'][1:]:
        path=ROOT/job['notebook'];nb=read(path);_,rest=nb['cells'][0]['source'].split('\n',1)
        nb['cells'][0]['source']='RECOVERY_GATES = '+repr({'1':saved})+'\n'+rest
        save(path,nb);save(HERE/f"job{job['job']:02d}_release.json",dict(notebook_sha256=sha(path),gate=saved))
    print('残15戦を解除:',saved['kernel_ref'],'v1 / stage時計維持')
if __name__=='__main__':release()
