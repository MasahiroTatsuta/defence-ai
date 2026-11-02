"""保存済み原票にarchiveと実episodeの検査を順に接続。公開版の独立固定は未接続。"""
import hashlib,json,sys
from pathlib import Path
from archive_audit import audit as audit_archive
from episode_audit import audit as audit_episodes

H=Path(__file__).resolve().parent;ROOT=H.parents[1];sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import verify_bundle

def audit(archive,spec,bundle,reference,output_relative):
 root=Path(archive).resolve();rel=Path(output_relative)
 if rel.is_absolute() or '..' in rel.parts:raise ValueError('unsafe output directory')
 out=(root/rel).resolve()
 if not out.is_relative_to(root) or not out.is_dir():raise ValueError('missing output directory')
 verify_bundle(Path(bundle),reference)
 if reference['archive']['sha256']!=spec['source_archive_sha256'] or reference['manifest_sha256']!=spec['source_manifest_sha256']:raise ValueError('independent source reference mismatch')
 a=audit_archive(root,spec)
 e=audit_episodes(out)
 return {'status':'local_archive_and_episode_checks_only','archive':a,'episodes':e,'source_bundle_verified':True,
         'api_origin_independently_verified':False,'saved_source_version_independently_verified':False,'main_release':False}
