"""SPR 実ZIP7合格後だけ実行：提出用ZIPをsubmissions/とDesktopへ複製し、log.mdへ追記する。競技投稿はしない（投稿はユーザー）。"""
import shutil
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp
TARGET='learnerr0_spr_v120_20261213_experimental.zip'
def export():
 a=read(HERE/'analysis.json');actual=read(HERE/'actual_zip.json');assert a['verdict']=='actual_ZIP7_passed' and a['actual_zip']['sha256']==actual['zip_sha256']
 source=HERE/actual['name'];assert sha(source)==actual['zip_sha256'] and source.stat().st_size==actual['bytes']<64*1024**2
 done=HERE/'export.json';assert not done.exists()
 paths=[]
 for folder in (ROOT/'submissions',Path.home()/'Desktop'):
  dest=folder/TARGET;assert not dest.exists();shutil.copy2(source,dest);assert sha(dest)==actual['zip_sha256'];paths.append(str(dest))
 with (ROOT/'submissions/log.md').open('a') as log:
  e=ROOT/'experiments/2026-12-13_spr-screen/analysis.json';verdict=read(e)['verdict'] if e.exists() else '試験の判定はまだ'
  log.write(f"\n2026-12 SPR（LCD＋突破役の先行：最初から高く速く・高く速い相手を避ける、大きく狙う案）: 試験660 {verdict}、v1.2.0実ZIP7戦合格、{TARGET}、SHA {actual['zip_sha256']}、{actual['bytes']}bytes/{len(actual['members_sha256'])}flat。提出するかはユーザー判断。競技投稿は未実施（投稿はユーザー）。\n")
 save(done,dict(status='exported_for_final_check_slot_proposal',at=stamp(),paths=paths,sha256=actual['zip_sha256'],bytes=actual['bytes'],competition_submission=False,selected_submission_unchanged='slots unchanged until the user decides'))
 return paths
if __name__=='__main__':print(export())
