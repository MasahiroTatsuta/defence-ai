"""475固定Sourceへ候補patchを作る。実行口は必ず拒否、原本と提出ZIPは不変。"""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SOURCE = ROOT/'experiments/2026-10-29_o1-raw-live-v4/bundles/o1_raw_learning_sources.zip'
REFERENCE = ROOT/'experiments/2026-10-29_o1-raw-live-v4/source_reference.json'
B26 = ROOT/'submissions/learnerb26_20261017_experimental.zip'
AUDIT = ROOT/'experiments/2026-11-02_pmix-audit/opponent_audit.json'
OUT = HERE/'candidate'

def sha(b): return hashlib.sha256(b).hexdigest()
def replace_once(text, old, new):
    if text.count(old) != 1: raise ValueError('patch anchor changed: '+old[:80])
    return text.replace(old,new,1)

def main():
    if OUT.exists(): raise FileExistsError('candidate already exists')
    ref=json.loads(REFERENCE.read_text()); raw=SOURCE.read_bytes()
    if sha(raw)!=ref['archive']['sha256']: raise ValueError('source archive SHA mismatch')
    audit=json.loads(AUDIT.read_text())['B26']
    if sha(B26.read_bytes())!=audit['zip_sha256']:raise ValueError('B26 ZIP SHA mismatch')
    OUT.mkdir()
    with zipfile.ZipFile(SOURCE) as z:
        if z.testzip():raise ValueError('source CRC failure')
        actual={i.filename:sha(z.read(i)) for i in z.infolist() if not i.is_dir()}
        expected={k:v['sha256'] for k,v in ref['files'].items()}
        if actual.pop('source_manifest.json', None) != ref['manifest_sha256'] or actual != expected:raise ValueError('source member manifest mismatch')
        z.extractall(OUT)
    with zipfile.ZipFile(B26) as z:
        if z.testzip() or {n:sha(z.read(n)) for n in z.namelist()}!=audit['members']:
            raise ValueError('B26 member mismatch')
        target=OUT/'repo/B26';target.mkdir()
        for n in z.namelist():(target/n).write_bytes(z.read(n))
    shutil.copy2(HERE/'pmix_route.py',OUT/'helpers/pmix_route.py')
    (OUT/'helpers/pmix_b26_members.json').write_text(json.dumps(audit['members'],sort_keys=True,indent=2)+'\n')
    model=OUT/'helpers/pool_models.py';s=model.read_text()
    s=replace_once(s,"        cfg=self.config['pool'];idx=self.pool_index;own,enemy=self.teams\n", "        cfg=self.config['pool'];idx=self.pool_index;own,enemy=self.teams\n        from pmix_route import opponent\n        self.pool_opponent_kind = opponent(cfg['arm'], idx)\n")
    start=s.index("        if cfg['mode']=='smoke' and cfg['arm']=='A':")
    end=s.index('        ret[enemy]=base',start)
    s=s[:start]+"        base=dict(Policy='H4' if self.pool_opponent_kind=='H4' else 'FrozenL50',Weight=-1,Suffix='',MultiPort=False)\n"+s[end:]
    s=replace_once(s,"                      opponent=self.pool_opponent,base_opponent=self.pool_base_opponent,scenario_sha256=digest(scenario),", "                      opponent=self.pool_opponent,opponent_kind=self.pool_opponent_kind,base_opponent=self.pool_base_opponent,scenario_sha256=digest(scenario),")
    model.write_text(s)
    adapter=OUT/'helpers/training_adapter.py';s=adapter.read_text()
    s=replace_once(s,'        self.env=env\n        self.trainable,self.fixed=check_trainable(env,train_args)',"        self.env=env\n        from pmix_route import select_binding\n        b26_members=json.loads((Path(__file__).parent/'pmix_b26_members.json').read_text())\n        binding=select_binding(env,binding,b26_members)\n        self.trainable,self.fixed=check_trainable(env,train_args)")
    s=replace_once(s,'                outer_distribution_samples=0,shared_policy_instances=int(bool(self.fixed)))',"                outer_distribution_samples=0,shared_policy_instances=int(bool(self.fixed)),\n                opponent_kind=self.env.pool_info['opponent_kind'])")
    adapter.write_text(s)
    for mode in ('smoke','main'):
        for old,arm in [('Ctrain','Ctrain'),('O1_raw','Pmix')]:
            olddir=OUT/mode/old;newdir=OUT/mode/arm
            cfg=json.loads((olddir/'config.json').read_text());cfg['pool']['arm']=arm;cfg['match_maker_args']['pool']['arm']=arm;cfg['save_dir']=cfg['save_dir'].replace('/O1_raw/', '/Pmix/')
            seed=27810000 if mode=='smoke' else 27812000
            cfg['pool']['seed']=seed;cfg['match_maker_args']['pool']['seed']=seed;cfg['match_maker_args']['seed']=seed
            if olddir!=newdir:olddir.rename(newdir)
            (newdir/'config.json').write_text(json.dumps(cfg,sort_keys=True,indent=2)+'\n')
    launcher=OUT/'run_native.py';launcher.write_text('raise RuntimeError("PREPARATION ONLY: Pmix native launch is not wired or approved")\n')
    changes={str(p.relative_to(OUT)):sha(p.read_bytes()) for p in OUT.rglob('*') if p.is_file()}
    (HERE/'candidate_manifest.json').write_text(json.dumps({'status':'prepared_only_not_launchable','base_sha256':sha(raw),'b26_zip_sha256':sha(B26.read_bytes()),'candidate_files':changes},sort_keys=True,indent=2)+'\n')
    print('candidate prepared:',len(changes),'files')
if __name__=='__main__':main()
