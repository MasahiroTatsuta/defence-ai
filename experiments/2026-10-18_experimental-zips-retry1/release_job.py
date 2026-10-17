"""指定された前段の全API回収・独立監査後だけ実ZIP後続を解除する。"""
import argparse
import ast
from pathlib import Path
from pool_data import read,save,sha
from recover import verify_api
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]

def release(number):
    spec=read(HERE/'campaign.json');job=spec['jobs'][number-1];gates={}
    assert job['requires'] and not (HERE/f'job{number:02d}/execution.json').exists()
    for n in job['requires']:
        predecessor=spec['jobs'][n-1];saved=read(HERE/f'job{n:02d}/recovery_report.json')
        assert saved==verify_api(HERE/f'job{n:02d}/recovered',predecessor,spec,ROOT/predecessor['notebook'])
        assert read(HERE/f'job{n:02d}/audit.json')['status']=='passed'
        gates[str(n)]=saved
    path=ROOT/job['notebook'];nb=read(path);first=nb['cells'][0]['source']
    current=ast.literal_eval(ast.parse(first).body[0].value);assert current in ({},gates)
    nb['cells'][0]['source']='RECOVERY_GATES = '+repr(gates)+'\n'+first.split('\n',1)[1]
    save(path,nb);save(HERE/f'job{number:02d}_release.json',dict(status='released',job=number,notebook_sha256=sha(path),gates=gates))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--job',type=int,choices=[2,3,4],required=True);release(p.parse_args().job)
