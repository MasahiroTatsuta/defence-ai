"""既存完走pairの固定batchだけを再検査。Trainer/Generatorを起動しない。"""
import json,os,subprocess,sys
from pathlib import Path

def run(runtime,out):
    if sys.platform!='linux' or sys.version_info[:2]!=(3,10):raise RuntimeError('Kaggle Linux Python3.10 only')
    from io_utils import read,save,sha
    from terminal_batch import validate_fixed_batch_report
    proof=read(out/'training_input_proof.json');assert proof['completed_training_matches']==8
    uuids=[]
    for arm in ('Ctrain','O1'):
        folder=out/'smoke'/arm
        for name in ('fixed_batch_check.json','fixed_batch_check.log'):
            p=folder/name
            if p.exists():p.rename(folder/('original_'+name))
        with (folder/'fixed_batch_check.log').open('x') as log:
            subprocess.run([sys.executable,'-B',str(runtime/'gpu_verify.py'),'--batch',str(folder/'fixed_batch.pt'),
                '--reference-train',str(runtime/'reference_train.py'),'--candidate-train',str(runtime/'repo/handyrl/train.py'),
                '--candidate-sha',sha(runtime/'repo/handyrl/train.py'),'--out',str(folder/'fixed_batch_check.json')],
                cwd=runtime/'repo',env=dict(os.environ),stdout=log,stderr=subprocess.STDOUT,check=True,timeout=60)
        report=validate_fixed_batch_report(read(folder/'fixed_batch_check.json'));uuids.append(report['gpu_uuid'])
    if len(set(uuids))!=1 or uuids[0]=='None':raise ValueError('fixed-batch recheck GPU differs')
    save(out/'recheck_result.json',dict(status='passed',additional_training_matches=0,
        original_training_gpu_uuid=proof['original_training_gpu_uuid'],fixed_batch_recheck_gpu_uuid=uuids[0],
        both_training_arms_same_original_gpu=True,both_fixed_batch_arms_same_recheck_gpu=True))

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
