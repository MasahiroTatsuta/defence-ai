"""前回のsingle-GPU検査を、一Notebook一群の準備案へ安全に分割する。"""
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1]
def replace(s,a,b):
 if s.count(a)!=1:raise ValueError('split anchor changed: '+a[:70])
 return s.replace(a,b,1)
def main():
 outputs=[H/'native_runner_single.py',H/'native_verify_single.py',H/'episode_audit_split.py']
 if any(p.exists() for p in outputs):raise FileExistsError('split candidate exists')
 s=(ROOT/'experiments/2026-11-02_pmix-native-prep/native_runner.py').read_text()
 s=replace(s,'def run_arms(runtime,out,deadline,arm_runner,validate_fixed):','def run_arms(runtime,out,deadline,arm_runner,validate_fixed,selected):')
 marker="    uuids = []" # actual spacing differs
 old="    uuids=[]\n    for label,config,offset in rows:"
 new="    if selected not in {row[0] for row in rows}:raise ValueError('unknown selected arm')\n    rows=tuple(row for row in rows if row[0]==selected)\n    uuids=[]\n    for label,config,offset in rows:"
 s=replace(s,old,new).replace("'arms':4", "'arms':1")
 outputs[0].write_text(s)
 s=(ROOT/'experiments/2026-11-02_pmix-notebook-runner/native_verify_pmix.py').read_text()
 s=replace(s,'def verify(runtime, out, mode):','def verify(runtime, out, mode, selected):')
 s=replace(s,'    for arm in ("Ctrain", "Pmix", "Pmix-route0", "Pmix-route4"):','    if selected not in ("Ctrain", "Pmix", "Pmix-route0", "Pmix-route4"):raise ValueError("unknown selected arm")\n    for arm in (selected,):')
 old='    if mode == "smoke" and scenarios["Ctrain"] != scenarios["Pmix"]:\n        raise ValueError("疎通の初期物理条件が不一致")'
 s=replace(s,old,'    # 異なるNotebook間の初期物理は全API回収後にhost側で照合する。')
 s=replace(s,'if __name__ == "__main__": verify(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])','if __name__ == "__main__": verify(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4])')
 outputs[1].write_text(s)
 s=(ROOT/'experiments/2026-11-02_pmix-pipeline/episode_audit.py').read_text()
 s=replace(s,'def audit(output):\n root=Path(output);arms=', 'def audit(outputs):\n arms=')
 s=replace(s,"  folder=root/'smoke'/label;report=", "  folder=Path(outputs[label])/'smoke'/label;report=")
 s=replace(s,"physics={};uuids=[];count=0", "physics={};uuids=[];gpu_names=[];count=0")
 s=replace(s,"  uuids.append(report['gpu_uuid'])", "  uuids.append(report['gpu_uuid']);gpu_names.append(ready['gpu_name'])")
 s=replace(s," if len(set(uuids))!=1 or any(physics[('Ctrain',i)]!=physics[('Pmix',i)] for i in range(4)):raise ValueError('same GPU/scenario/physics mismatch')", " if len(set(gpu_names))!=1 or 'T4' not in gpu_names[0] or any(physics[('Ctrain',i)]!=physics[('Pmix',i)] for i in range(4)):raise ValueError('same GPU model/scenario/physics mismatch')")
 s=replace(s,"'gpu_uuid':uuids[0]", "'gpu_uuids':uuids,'gpu_model':gpu_names[0]")
 s=replace(s,"   for block in e['blocks']:\n    f=p.parent/block['file']\n    if not f.is_file() or f.stat().st_size!=block['bytes'] or sha(f)!=block['sha256']:raise ValueError('episode block missing or altered')", "   blocks=e['blocks']\n   if not isinstance(blocks,list) or not blocks or type(e.get('steps')) is not int or e['steps']<=0:raise ValueError('episode blocks missing')\n   if sum(x.get('steps',0) for x in blocks)!=e['steps']:raise ValueError('episode step count mismatch')\n   names=set()\n   for block in blocks:\n    name=block['file'];rel=Path(name)\n    if rel.is_absolute() or len(rel.parts)!=1 or name in names or type(block.get('steps')) is not int or block['steps']<=0 or block.get('audit_passed') is not True:raise ValueError('invalid episode block')\n    names.add(name);f=p.parent/rel\n    if not f.is_file() or f.stat().st_size!=block['bytes'] or sha(f)!=block['sha256']:raise ValueError('episode block missing or altered')")
 outputs[2].write_text(s)
 print('split candidates generated; launch/release remain disabled')
if __name__=='__main__':main()
