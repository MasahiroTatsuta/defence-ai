"""W2 実ZIP7合格後だけ実行：提出用ZIPをsubmissions/とDesktopへ複製し、log.mdへ追記する。競技投稿はしない。"""
import shutil
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp
TARGET='learnerr0_w2_v120_20261124_experimental.zip'
def export():
 a=read(HERE/'analysis.json');actual=read(HERE/'actual_zip.json');assert a['verdict']=='actual_ZIP7_passed' and a['actual_zip']['sha256']==actual['zip_sha256']
 source=HERE/actual['name'];assert sha(source)==actual['zip_sha256'] and source.stat().st_size==actual['bytes']<64*1024**2
 done=HERE/'export.json';assert not done.exists()
 paths=[]
 for folder in (ROOT/'submissions',Path.home()/'Desktop'):
  dest=folder/TARGET;assert not dest.exists();shutil.copy2(source,dest);assert sha(dest)==actual['zip_sha256'];paths.append(str(dest))
 with (ROOT/'submissions/log.md').open('a') as log:
  log.write(f"\n2026-11-24 W2（D2＋支援機の弾温存：担当でない間、残り2発以下なら護衛でも侵入航跡でもない航跡へ撃たない）: 探索540 noninferior・独立追試720 noninferior（最終noninferior、対D2）、v1.2.0実ZIP7戦合格、{TARGET}、SHA {actual['zip_sha256']}、{actual['bytes']}bytes/21flat。公開比較・提出枠の候補（ユーザー判断）。競技投稿は未実施（投稿はユーザー操作）。\n")
 save(done,dict(status='exported_for_final_check_slot_proposal',at=stamp(),paths=paths,sha256=actual['zip_sha256'],bytes=actual['bytes'],competition_submission=False,selected_submission_unchanged='slots unchanged until the user decides'))
 return paths
if __name__=='__main__':print(export())
