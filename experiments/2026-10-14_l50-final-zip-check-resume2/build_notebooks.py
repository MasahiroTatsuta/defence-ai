"""実L50 ZIPを固定したoffline4戦・1戦合格後の3戦を生成。stdlibのみ。"""
import ast
from common import *


def build():
    original=read(ROOT/'experiments/2026-10-12_v110-baseline-resume/campaign.json')
    restored=read(HERE/'package_verification.json')
    assert restored['status']=='l50_zip_static_verified'
    zip_path=ROOT/restored['zip_path']
    assert sha(zip_path)==restored['zip_sha256'] and sha(Path(restored['desktop_path']))==sha(zip_path)
    frozen=read(FROZEN/'bundle_manifest.json')
    assert sha(FROZEN/'bundle_manifest.json')==original['bundle_manifest_sha256']
    helpers={Path(n).name:(FROZEN/n).read_text() for n in frozen['files'] if n.startswith('helpers/')}
    for name in ('validate_seeded.py','probe_l50.py','candidate_agent.py','static_mask.py'):
        helpers[name]=(HERE/name).read_text()
    for name,digest in original['variants_sha256'].items():
        assert sha(HERE/name)==digest
    schedule=[dict(condition='L50_'+opponent,agent='FinalL50',
        opponent='Agents/BenchMark' if opponent=='BenchMark' else 'H4',color=color,seed=26101401)
        for opponent,color in [('BenchMark','Red'),('BenchMark','Blue'),('H4','Red'),('H4','Blue')]]
    jobs=[dict(job=i,name=f'job{i:02d}',slug=f'defence-ai{247+i}',version=1,
        notebook=f'kaggle_nb/notebooks/l50_final_zip_resume2_j{i:02d}.ipynb',run_prefix=f'l50_final_zip_resume2_j{i:02d}_',
        schedule=schedule[:1] if i==1 else schedule[1:],requires=[] if i==1 else [1],timeout_seconds=14400)
        for i in (1,2)]
    campaign={k:v for k,v in original.items() if k not in ('jobs','reuse_proof_sha256')}
    campaign.update(campaign_id='l50_final_zip_resume2_v110_20261014',planned_matches=4,seeds=[26101401],
        jobs=jobs,max_parallel=1,monitor_hours=4,reused_matches=0,new_planned_matches=4,
        preimplementation_commit='e0025eb',preregistration_commit='801e2fb',
        performance_samples_added=0,primary='final ZIP compatibility only; no score adoption',secondary=None,
        independent_seed_units=0,submitted=False,public_server_verified=False,
        l50_zip_name=zip_path.name,l50_zip_path=restored['zip_path'],desktop_zip_path=restored['desktop_path'],
        l50_zip_sha256=restored['zip_sha256'],l50_zip_bytes=restored['zip_bytes'],
        l50_files=restored['files_sha256'],l50_files_sha256=restored['files_sha256'],
        torch_internal_ast_sha256=restored['torch_internal_ast_sha256'],
        torch_public_source_url=restored['torch_public_source_url'],
        source_proof_path=str((HERE/'package_verification.json').relative_to(ROOT)),
        source_proof_sha256=sha(HERE/'package_verification.json'),source_proof_status='l50_zip_static_verified',
        helpers_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in helpers.items()},
        notebook_status='complete after all assigned final ZIP raw checks')
    save(HERE/'campaign.json',campaign)
    templates=read(HERE/'notebook_templates.json')['cells']
    hashes={}
    for job in jobs:
        first=f'SPEC = {campaign!r}\nJOB = {job!r}\nHELPER_FILES = {helpers!r}\n'+templates['first']
        cells=[first,*[templates[n] for n in ('second','third','fourth')]]
        for content in cells:ast.parse(content)
        notebook=dict(nbformat=4,nbformat_minor=5,metadata=dict(
            kernelspec=dict(display_name='Python 3',language='python',name='python3'),language_info=dict(name='python',version='3.10')),
            cells=[dict(cell_type='code',id=f'cell-{i+1}',metadata={},execution_count=None,outputs=[],source=s) for i,s in enumerate(cells)])
        path=ROOT/job['notebook'];save(path,notebook);hashes[job['notebook']]=sha(path)
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),notebooks_sha256=hashes,
        source_bundle_manifest_sha256=campaign['bundle_manifest_sha256'],helper_sha256=campaign['helpers_sha256'],
        sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},native_execution_performed=False,planned_matches=4,
        notebook_templates_sha256=sha(HERE/'notebook_templates.json'),l50_zip_sha256=campaign['l50_zip_sha256']))
    print('Generated exact L50 ZIP notebooks: pilot1 / gated3; no native execution or POST.')


if __name__=='__main__':
    build()
