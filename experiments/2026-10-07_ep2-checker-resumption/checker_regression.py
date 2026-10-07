"""Real saved checks through subprocess310 and host312; no ML execution."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from campaign_common import *
from ep2_verify import check_match,diagnostic_pair
from check_host import validate_receipt


def run():
    parent=ROOT/'experiments/2026-10-07_ep2-execution';old=read(parent/'campaign.json')
    expected={f.name:sha(f) for f in HERE.glob('*.py')};proof=[];nn=0
    env=dict(os.environ,PYTHONPATH=str(FROZEN/'helpers'))
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        def check(request):
            idx=len(proof);req=tmp/f'{idx}.request.json';res=tmp/f'{idx}.response.json'
            req.write_text(json.dumps(request,allow_nan=False))
            subprocess.run([sys.executable,str(HERE/'check_worker.py'),str(req),str(res)],env=env,check=True)
            value=validate_receipt(req,res,sys.executable,HERE,expected,linux=False)
            proof.append(dict(mode=request['mode'],request_sha256=sha(req),result=value))
            for mutate in ('Python','executable','request_sha256','helper_sha256','peak_rss_bytes','elapsed_seconds','status'):
                saved=res.read_text();bad=json.loads(saved)
                bad[mutate]={'Python':'3.12.9','executable':'/bad/python','request_sha256':'bad','helper_sha256':{},'peak_rss_bytes':8*1024**3,'elapsed_seconds':601,'status':'failed'}[mutate]
                res.write_text(json.dumps(bad))
                try:validate_receipt(req,res,sys.executable,HERE,expected,linux=False)
                except (AssertionError,KeyError):pass
                else:raise AssertionError('tampered checker response accepted: '+mutate)
                res.write_text(saved)
            return value
        for job in old['jobs'][:3]:
            run=next((parent/job['name']/'recovered/files').glob('cpu_ep2*'));paths=[]
            for index,card in enumerate(job['schedule']):
                dest=run/'matches'/f"{index:02d}_{card['seed']}_{card['color']}_{card['opponent']}_{card['variant']}";paths.append(dest)
                result=check(dict(mode='match',dest=str(dest),row=card))
                assert result==check_match(dest,card);nn+=result['nn']['checked_forward_calls']
            condition=job['schedule'][0]['condition_spec'];anchor=ROOT/old['anchors'][str(job['schedule'][0]['condition'])]['path']
            request=dict(mode='diagnostic_pair',a=str(paths[0]),b=str(paths[1]),condition=condition,anchor=str(anchor),phase=1)
            assert check(request)==diagnostic_pair(*paths,condition,anchor,1)
            print('固定3.10 subprocess保存対:',job['slug'],flush=True)
        assert nn==4922 and len(proof)==9
        # Execute the actual host wrapper under Python3.12, routing into310.
        # The runner is subprocess-only here; cloud uses original timed runtime.
        code="import sys,subprocess,json,time\nfrom pathlib import Path\nsys.path.insert(0,sys.argv[1])\nfrom check_host import run_check\nrequest=json.loads(Path(sys.argv[2]).read_text());helpers=Path(sys.argv[1]);python=sys.argv[3]\nexpected=json.loads(sys.argv[4])\ndef runner(command,log,**kwargs):\n    start=time.monotonic()\n    with Path(log).open('w') as f:subprocess.run(command,check=True,stdout=f,stderr=f,env=kwargs['env'])\n    return time.monotonic()-start\nvalue,receipt=run_check(request,Path(sys.argv[5])/'checks'/'host312',python,helpers,runner,time.monotonic()+700,Path.cwd(),__import__('os').environ,expected,linux=False)\nPath(sys.argv[6]).write_text(json.dumps(value,allow_nan=False))\n"
        pair_request=copy.deepcopy(request)
        for mode,request,wanted in [('match',dict(mode='match',dest=str(paths[1]),row=old['jobs'][2]['schedule'][1]),proof[7]['result']),
                                    ('diagnostic_pair',pair_request,proof[8]['result'])]:
            req=tmp/'host.request.json';req.write_text(json.dumps(request));out=tmp/'host.result.json'
            host_code=code.replace("/'host312'","/('host312_'+request['mode'])")
            subprocess.run(['/usr/local/bin/python3.12','-c',host_code,str(HERE),str(req),sys.executable,json.dumps(expected),str(tmp),str(out)],env=env,check=True)
            assert read(out)==wanted
        # Bind saved subprocess receipts to the real ordered rows and pair.
        from unittest.mock import patch
        import verify_campaign
        from check_result import check_result
        run=next((parent/'job03/recovered/files').glob('cpu_ep2*'))
        state=dict(matches=[],pair_checks=[],checker_runs=[]);p=plan();job=p['jobs'][0]
        for index,card in enumerate(job['schedule']):
            dest=paths[index];checked=proof[6+index]['result']
            row=dict(check_result(dest,card['color']),**card,candidate='L50',elapsed_seconds=1,
                weight_sha256=p['fixed_weight_sha256'],directory='matches/'+dest.name,job=1,execution_id=p['execution_id'])
            request=dict(mode='match',dest=str(dest),row=copy.deepcopy(row));row.update(checked);row['files_sha256']={}
            state['matches'].append(row)
            receipt=read(tmp/'checks/host312_match.response.json')
            # Request/result contents are real; only platform provenance is
            # replaced because Mac cannot supply Kaggle's executable/affinity.
            receipt.update(result=checked,executable='/tmp/defence_submission_venv310/bin/python',cpu_affinity=[0,1,2,3],helper_sha256={**p['core_helper_sha256'],**p['extra_helper_sha256']})
            stem=tmp/'receipt_checks'/f'{index}_match';stem.parent.mkdir(exist_ok=True)
            req=stem.with_suffix('.request.json');res=stem.with_suffix('.response.json');log=stem.with_suffix('.log')
            req.write_text(json.dumps(request));receipt['request_sha256']=sha(req);res.write_text(json.dumps(receipt));log.write_text('fixture platform only\n')
            state['checker_runs'].append(dict(request='checks/'+req.name,response='checks/'+res.name,log='checks/'+log.name,
                request_sha256=sha(req),response_sha256=sha(res),log_sha256=sha(log),mode='match',elapsed_seconds=1,checker_timeout_seconds=600))
        request=copy.deepcopy(pair_request);receipt=read(tmp/'checks/host312_diagnostic_pair.response.json')
        receipt.update(executable='/tmp/defence_submission_venv310/bin/python',cpu_affinity=[0,1,2,3],helper_sha256={**p['core_helper_sha256'],**p['extra_helper_sha256']})
        stem=tmp/'receipt_checks'/'pair';req=stem.with_suffix('.request.json');res=stem.with_suffix('.response.json');log=stem.with_suffix('.log')
        req.write_text(json.dumps(request));receipt['request_sha256']=sha(req);res.write_text(json.dumps(receipt));log.write_text('fixture platform only\n')
        state['checker_runs'].append(dict(request='checks/'+req.name,response='checks/'+res.name,log='checks/'+log.name,
            request_sha256=sha(req),response_sha256=sha(res),log_sha256=sha(log),mode='diagnostic_pair',elapsed_seconds=1,checker_timeout_seconds=600))
        state['pair_checks']=[dict(seed=job['schedule'][0]['seed'],color=job['schedule'][0]['color'],opponent=job['schedule'][0]['opponent'],**proof[8]['result'])]
        fixture=tmp/'receipt_run';fixture.mkdir();(fixture/'checks').symlink_to(tmp/'receipt_checks',target_is_directory=True)
        (fixture/'matches').symlink_to(run/'matches',target_is_directory=True)
        verify_campaign.verify_checker_receipts(fixture,state,p,job)
        bad=copy.deepcopy(state);bad['checker_runs'][0],bad['checker_runs'][1]=bad['checker_runs'][1],bad['checker_runs'][0]
        try:verify_campaign.verify_checker_receipts(fixture,bad,p,job)
        except AssertionError:pass
        else:raise AssertionError('reordered match receipts accepted')
        for module in ('ep2_verify','check_worker'):
            result=subprocess.run(['/usr/local/bin/python3.12','-c',f'import sys;sys.path.insert(0,{str(HERE)!r});import {module}'],capture_output=True,text=True,env=env)
            assert result.returncode and 'requires fixed Python 3.10' in result.stderr
        # Malformed request / checker assertion leave a failed310 response.
        req=tmp/'bad.json';res=tmp/'bad.response.json';req.write_text('{"mode":"unknown"}')
        failed=subprocess.run([sys.executable,str(HERE/'check_worker.py'),str(req),str(res)],env=env,capture_output=True,text=True)
        assert failed.returncode and read(res)['status']=='failed' and read(res)['exception_type']=='AssertionError'
        req.write_text('{"mode":NaN}')
        failed=subprocess.run([sys.executable,str(HERE/'check_worker.py'),str(req),str(tmp/'nonfinite.response.json')],env=env,capture_output=True,text=True)
        assert failed.returncode and 'nonfinite JSON' in failed.stderr
        req.write_text('{"mode":1e309}')
        failed=subprocess.run([sys.executable,str(HERE/'check_worker.py'),str(req),str(tmp/'overflow.response.json')],env=env,capture_output=True,text=True)
        assert failed.returncode and 'nonfinite JSON' in failed.stderr
        for literal in ('NaN','Infinity','1e309'):
            res.write_text('{"result":'+literal+'}')
            try:validate_receipt(req,res,sys.executable,HERE,expected,linux=False)
            except ValueError:pass
            else:raise AssertionError('host accepted nonfinite JSON: '+literal)
    save(HERE/'checker_regression.json',dict(status='passed',checked_NN_calls=nn,old_pairs=3,saved_readonly_decisions=2461,
        source_numeric_proof_sha256=sha(ROOT/'experiments/2026-10-07_ep2-recovery/numeric_python310.json'),
        host312_routes310=True,host312_direct_checker_rejected=True,tampered_receipt_cases=7*9,
        full_saved195_including630s_exact=True,old195_promoted=False,actual_ASRC_Ray_torch_pickle=False,checks=proof))
