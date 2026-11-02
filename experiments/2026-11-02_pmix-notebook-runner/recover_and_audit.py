"""全API回収→archive照合への接続。原票未取得で成功票を作らない。"""
import sys
from pathlib import Path
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'2026-11-02_pmix-pipeline'))
from recover_all import fetch
from archive_audit import audit

def recover(owner,slug,archive,cap_bytes,spec,**transport):
    snapshot=fetch(owner,slug,archive,cap_bytes,**transport)
    # error/cancelも全原票を保存するが、成功時だけPmix独立検査へ進む。
    if snapshot['remote_status']!='complete':
        return {'status':'failed_originals_recovered','raw':snapshot,'main_release':False}
    checked=audit(archive,spec)
    return {'status':'archive_checked_pending_episode_audit','raw':snapshot,'archive':checked,'main_release':False}

if __name__=='__main__':raise RuntimeError('PREPARATION ONLY: controller and launch authorization are not wired')
