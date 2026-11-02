"""既存候補をSHA照合し、Policy検証済みSHAの原票出力を追加。起動は拒否のまま。"""
import hashlib,json,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1]
BASE=ROOT/'experiments/2026-11-02_pmix-native-prep/candidate';REF=BASE.parent/'candidate_manifest.json';OUT=H/'candidate'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 if OUT.exists():raise FileExistsError('candidate exists')
 ref=json.loads(REF.read_text())['files'];actual={str(p.relative_to(BASE)):sha(p) for p in BASE.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
 if ref!=actual:raise ValueError('base candidate changed')
 shutil.copytree(BASE,OUT,ignore=shutil.ignore_patterns('__pycache__'))
 p=OUT/'helpers/training_adapter.py';s=p.read_text()
 before='            self.session=make_frozen(binding[\'package\'],binding[\'members\'],allowed_names=names)\n            self.session.reset()'
 after="            self.session=make_frozen(binding['package'],binding['members'],allowed_names=names)\n            self.pmix_verified_weight_sha256=binding['members']['model.pth']\n            self.session.reset()"
 if s.count(before)!=1:raise ValueError('session anchor changed')
 s=s.replace(before,after,1)
 before="                opponent_kind=self.env.pool_info['opponent_kind'])"
 after="                opponent_kind=self.env.pool_info['opponent_kind'],\n                verified_opponent_weight_sha256=getattr(self,'pmix_verified_weight_sha256',None))"
 if s.count(before)!=1:raise ValueError('receipt anchor changed')
 p.write_text(s.replace(before,after,1))
 files={str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()}
 (H/'candidate_manifest.json').write_text(json.dumps({'status':'prepared_only_not_launchable','base_manifest_sha256':sha(REF),'files':files},sort_keys=True,indent=2)+'\n')
 print('candidate files',len(files))
if __name__=='__main__':main()
