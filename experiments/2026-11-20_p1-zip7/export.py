"""P1 実ZIP7合格後だけ実行：提出用ZIPをsubmissions/とDesktopへ複製し、log.mdへ追記する。競技投稿はしない。"""
import shutil
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp
TARGET='learnerr0_p1_v120_20261120_experimental.zip'
def export():
 a=read(HERE/'analysis.json');actual=read(HERE/'actual_zip.json');assert a['verdict']=='actual_ZIP7_passed' and a['actual_zip']['sha256']==actual['zip_sha256']
 source=HERE/actual['name'];assert sha(source)==actual['zip_sha256'] and source.stat().st_size==actual['bytes']<64*1024**2
 done=HERE/'export.json';assert not done.exists()
 paths=[]
 for folder in (ROOT/'submissions',Path.home()/'Desktop'):
  dest=folder/TARGET;assert not dest.exists();shutil.copy2(source,dest);assert sha(dest)==actual['zip_sha256'];paths.append(str(dest))
 with (ROOT/'submissions/log.md').open('a') as log:
  log.write(f"\n2026-11-20 P1（S1a＋通過阻止：自陣へ侵入する相手機に最寄りの支援機1機がtargetとturnを向ける）: 探索540 noninferior・独立追試720 superior（最終noninferior）、v1.2.0実ZIP7戦合格、{TARGET}、SHA {actual['zip_sha256']}、{actual['bytes']}bytes/17flat。提出2枠の案は①S1a②P1（R0と入れ替え、ユーザー判断）。競技投稿は未実施（投稿はユーザー操作）。\n")
 save(done,dict(status='exported_for_final_check_slot_proposal',at=stamp(),paths=paths,sha256=actual['zip_sha256'],bytes=actual['bytes'],competition_submission=False,selected_submission_unchanged='slots 1:S1a 2:R0 until the user decides'))
 return paths
if __name__=='__main__':print(export())
