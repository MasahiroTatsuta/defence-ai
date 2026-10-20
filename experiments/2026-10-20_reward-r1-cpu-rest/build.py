"""初回原票を再監査し、凍結済み残21カードだけ接続。stdlibのみ。"""
import ast
import copy
import importlib.util
import json
import shutil
import sys
from pathlib import Path
from shared import HERE,ROOT,read,save,sha
ORIGINAL=ROOT/'experiments/2026-10-20_reward-r1-cpu-prepare'
FIRST=ROOT/'experiments/2026-10-20_reward-r1-cpu-first'


def first_gate():
    # 原本を直接監査。初回のnativeソース/Notebookは変更しない。
    sys.path.insert(0,str(ORIGINAL))
    spec=importlib.util.spec_from_file_location('original_first_audit',ORIGINAL/'audit.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    receipt=module.verify(FIRST/'job01/recovered')
    if receipt!=read(FIRST/'job01/recovery_report.json'):raise ValueError('first receipt changed')
    root,=(FIRST/'job01/recovered/files').glob('r1_cpu_smoke_001_*')
    return dict(kernel_ref=receipt['kernel_ref'],version=1,
        recovery_report_sha256=sha(FIRST/'job01/recovery_report.json'),
        api_inventory_sha256=receipt['archive_inventory_sha256'],
        evidence_inventory_sha256=sha(root/'evidence_inventory.json'),
        completion_sha256=sha(root/'completion.json'),verified_matches=3)


def build():
    gate=first_gate();save(HERE/'first_gate.json',gate)
    old=read(ORIGINAL/'campaign.json');spec=copy.deepcopy(old)
    runtime=HERE/'runtime';runtime.mkdir(exist_ok=True)
    for name,pin in old['helpers_sha256'].items():
        source=ORIGINAL/'runtime'/name
        if sha(source)!=pin:raise ValueError('original helper changed')
        shutil.copyfile(source,runtime/name)
    shutil.copyfile(HERE/'run_cpu.py',runtime/'run_cpu.py')
    spec['helpers_sha256']={p.name:sha(p) for p in runtime.iterdir() if p.is_file()}
    spec['kernel_inputs']=old['kernel_inputs']+[gate['kernel_ref']]
    spec['first_recovery_gate']=gate
    for job in spec['jobs'][1:5]:
        job.update(execution_connected=True,notebook=f"kaggle_nb/notebooks/reward_r1_cpu_rest_j{job['job']:02d}.ipynb",run_prefix=f"r1_cpu_smoke_{job['job']:03d}_")
    save(HERE/'campaign.json',spec)
    helpers={p.name:p.read_text() for p in runtime.iterdir() if p.is_file()}
    template=read(ROOT/old['jobs'][0]['notebook']);notebooks={}
    for job in spec['jobs'][1:5]:
        nb=copy.deepcopy(template);first=nb['cells'][0]['source'];tree=ast.parse(first);lines=first.splitlines(keepends=True)
        values={'RECOVERY_GATES':{'cpu_smoke_001':gate},'SPEC':spec,'JOB':job,'HELPER_FILES':helpers}
        edits=[]
        for node in tree.body:
            if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id in values:
                name=node.targets[0].id;edits.append((node.lineno-1,node.end_lineno,name+' = '+repr(values[name])+'\n'))
        for start,end,text in sorted(edits,reverse=True):lines[start:end]=[text]
        first=''.join(lines)
        marker='    network=probe_offline()'
        proof='''    # 保存済み初回3戦のAPI監査票とInput295原本への固定。
    gate=SPEC['first_recovery_gate']
    assert RECOVERY_GATES == {'cpu_smoke_001':gate}
    first_roots=[p.parent for p in find_inputs('/kaggle/input','evidence_inventory.json') if sha(p)==gate['evidence_inventory_sha256']]
    assert len(first_roots)==1, '初回3戦Input295 v1の原本が必要です'
    first_root=first_roots[0]
    assert sha(first_root/'completion.json')==gate['completion_sha256']
    for name,pin in read(first_root/'evidence_inventory.json').items():
        source=(first_root/name).resolve()
        assert source.is_relative_to(first_root.resolve()) and source.stat().st_size==pin['bytes'] and sha(source)==pin['sha256']
    save(OUT/'first_recovery_gate.json',gate)
'''
        assert first.count(marker)==1
        first=first.replace(marker,proof+marker).replace('R0/R1 CPU first triple','R0/R1 CPU remaining smoke')
        nb['cells'][0]['source']=first
        nb['cells'][2]['source']=nb['cells'][2]['source'].replace('timeout=6000',f"timeout={sum(map(len,job['blocks']))*1800+300}")
        for cell in nb['cells']:ast.parse(cell['source'],feature_version=(3,10))
        save(ROOT/job['notebook'],nb);notebooks[job['notebook']]=sha(ROOT/job['notebook'])
    build=dict(campaign_sha256=sha(HERE/'campaign.json'),notebooks_sha256=notebooks,
        sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},first_gate_sha256=sha(HERE/'first_gate.json'),
        original_campaign_sha256=sha(ORIGINAL/'campaign.json'),cards_changed=False,performance_released=False)
    save(HERE/'build_manifest.json',build)
    print('21 fixed smoke cards / 4 Notebooks built; native/API runs 0')

if __name__=='__main__':build()
