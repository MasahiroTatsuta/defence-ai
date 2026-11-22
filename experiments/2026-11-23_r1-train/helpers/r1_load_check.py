"""学習で出来た model.pth を、提出パッケージ（R0、SubmissionAgent）の model.pth と checkpoint.json の重みSHAだけ替えた複製に入れ、
提出Policy（getUserPolicy → CpuPolicy.step）として読み込んで、記録した観測で1陣営ぶん行動を出せることを確かめる（CPU、torch 2.7）。
315テンソルの名前・形がR0と同じで全て有限、行動が行動空間内であること、1手の時間も記録する。"""
import base64,hashlib,importlib,json,lzma,pickle,shutil,sys,time
from pathlib import Path


def main(package,weight,calls,dest):
    import torch
    torch.set_num_threads(1)
    package=Path(package);work=Path('/tmp')/'R1Agent'
    if work.exists():shutil.rmtree(work)
    shutil.copytree(package,work)
    new=torch.load(weight,map_location='cpu');old=torch.load(package/'model.pth',map_location='cpu')
    assert set(new)==set(old) and len(new)==len(old)==315 and all(tuple(new[k].shape)==tuple(old[k].shape) and new[k].dtype==old[k].dtype for k in old)
    assert all(bool(torch.isfinite(v).all()) for v in new.values() if v.is_floating_point())
    changed=sum(not torch.equal(new[k],old[k]) for k in old)
    shutil.copy2(weight,work/'model.pth');digest=hashlib.sha256((work/'model.pth').read_bytes()).hexdigest()
    ck=json.loads((work/'checkpoint.json').read_text());ck['sha256']=digest;(work/'checkpoint.json').write_text(json.dumps(ck,indent=2)+'\n')
    sys.path.insert(0,'/tmp');sys.path.insert(0,str(Path(__file__).resolve().parent))
    import r1lib
    mod=importlib.import_module('R1Agent');policy=mod.getUserPolicy({'userModelID':'0'});policy.reset()
    header=None;n=0;times=[]
    with lzma.open(calls,'rt',encoding='utf-8') as f:
        for line in f:
            r=json.loads(line)
            if r['kind']=='header':header=r;spaces=pickle.loads(base64.b64decode(header['spaces'],validate=True));continue
            if r['kind']!='step' or r['module']!='SubmissionAgent':continue
            args=r1lib.unpack(r['input']);agent=args[4]
            t=time.perf_counter();action=policy.step(args[0],0.,False,{},agent,spaces[0][agent],spaces[1][agent]);times.append(time.perf_counter()-t)
            assert spaces[1][agent].contains(action);n+=1
    out=dict(status='passed',tensors=len(new),changed_tensors=changed,model_sha256=digest,policy_steps=n,max_step_seconds=max(times),mean_step_seconds=sum(times)/len(times),
             loaded_as='getUserPolicy (CpuPolicy, strict load, checkpoint SHA check)')
    Path(dest).write_text(json.dumps(out,indent=1)+'\n');print('OUT r1_load_check',out,flush=True)


if __name__=='__main__':main(*sys.argv[1:5])
