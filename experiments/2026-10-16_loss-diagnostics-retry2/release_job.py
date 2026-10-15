"""必要な全前段が独立回収検査を通った後だけ、次Notebookの固定ゲートを埋める。通信なし。"""
import argparse
from pathlib import Path

from evidence import read, save, sha
from recover import verify_api

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def release(number):
    spec=read(HERE/'campaign.json'); job=spec['jobs'][number-1]
    assert number > 1
    gates={}
    for n in job['requires']:
        report=read(HERE/f'job{n:02d}'/'recovery_report.json')
        current=verify_api(HERE/f'job{n:02d}'/'recovered',spec['jobs'][n-1],spec,report['kernel_ref'].split('/')[1])
        assert report==current
        gates[str(n)]={k:report[k] for k in ('status','campaign_id','kernel_ref','receipt_sha256','archive_inventory_sha256','phase1_started_utc')}
    path=ROOT/job['notebook']; notebook=read(path)
    source=notebook['cells'][0]['source']; line,rest=source.split('\n',1)
    assert line.startswith('RECOVERY_GATES = ')
    notebook['cells'][0]['source']='RECOVERY_GATES = '+repr(gates)+'\n'+rest
    save(path,notebook)
    save(HERE/f'job{number:02d}_release.json',dict(job=number,gates=gates,notebook_sha256=sha(path)))
    print('固定前段を照合し解除:',number,'次にInputへ追加:',[v['kernel_ref']+' v1' for v in gates.values()])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('job',type=int); release(parser.parse_args().job)
