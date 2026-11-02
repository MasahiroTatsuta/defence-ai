"""生成した候補を別複製し、後半4試合のインデックスを接続。起動は拒否状態。"""
import hashlib,json,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1]
BASE=ROOT/'experiments/2026-11-02_pmix-source-prep/candidate';REF=BASE.parent/'candidate_manifest.json';OUT=H/'candidate'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    if OUT.exists():raise FileExistsError('candidate already exists')
    reference=json.loads(REF.read_text())['candidate_files']
    files={str(p.relative_to(BASE)):sha(p) for p in BASE.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    if files!=reference:raise ValueError('base candidate differs')
    shutil.copytree(BASE,OUT,ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy2(H/'route_offset.py',OUT/'helpers/route_offset.py')
    p=OUT/'helpers/pool_models.py';s=p.read_text()
    before="        cfg=self.config['pool'];idx=getattr(self,'pool_issued',0);self.pool_issued=idx+1\n        if idx>=cfg['max_issued']:raise RuntimeError('generation budget exhausted')\n        self.pool_index=idx;seed=cfg['seed']+idx"
    after="        cfg=self.config['pool'];issued=getattr(self,'pool_issued',0)\n        from route_offset import generation_index\n        idx=generation_index(cfg,issued);self.pool_issued=issued+1\n        self.pool_index=idx;seed=cfg['seed']+idx"
    if s.count(before)!=1:raise ValueError('source anchor changed')
    p.write_text(s.replace(before,after,1))
    f=OUT/'smoke/Pmix/config.json'
    for offset in (0,4):
        cfg=json.loads(f.read_text());cfg['pool']['route_index_offset']=offset;cfg['match_maker_args']['pool']['route_index_offset']=offset
        cfg['pool']['seed']=27810004;cfg['match_maker_args']['pool']['seed']=27810004;cfg['match_maker_args']['seed']=27810004
        cfg['save_dir']=cfg['save_dir'].replace('/smoke/Pmix/',f'/route/Pmix{offset}/')
        target=OUT/f'route/Pmix{offset}/config.json';target.parent.mkdir(parents=True);target.write_text(json.dumps(cfg,sort_keys=True,indent=2)+'\n')
    allfiles={str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()}
    (H/'candidate_manifest.json').write_text(json.dumps({'status':'not_launchable','base_candidate_manifest_sha256':sha(REF),'files':allfiles},indent=2,sort_keys=True)+'\n')
    print('prepared',len(allfiles),'files; native launch remains blocked')
if __name__=='__main__':main()
