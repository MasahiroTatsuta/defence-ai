"""先行2群/全4群を同一のraw episode検査器で検査する候補を作る。"""
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1]
def main():
 p=H/'staged_episodes_impl.py'
 if p.exists():raise FileExistsError('existing staged verifier')
 src=(ROOT/'experiments/2026-11-02_pmix-live-backend/episode_audit_split.py').read_text()
 old="def audit(outputs):\n arms=(('Ctrain','Ctrain',0,27810000),('Pmix','Pmix',0,27810000),('Pmix-route0','Pmix',0,27810004),('Pmix-route4','Pmix',4,27810004));physics={};uuids=[];gpu_names=[];count=0"
 new="""def audit(outputs,stage):
 arms=(('Ctrain','Ctrain',0,27810000),('Pmix','Pmix',0,27810000),('Pmix-route0','Pmix',0,27810004),('Pmix-route4','Pmix',4,27810004))
 if stage=='paired':arms=arms[:2]
 elif stage!='all':raise ValueError('invalid audit stage')
 if set(outputs)!={a[0] for a in arms}:raise ValueError('wrong stage arms')
 physics={};uuids=[];gpu_names=[];count=0"""
 if src.count(old)!=1:raise ValueError('episode audit contract changed')
 p.write_text(src.replace(old,new,1))
if __name__=='__main__':main()
