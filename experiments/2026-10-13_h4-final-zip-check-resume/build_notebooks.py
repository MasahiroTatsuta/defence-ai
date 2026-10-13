"""実H4 ZIPを使う新版offline・cold4戦を2保存版に固定する。stdlibのみ。"""
import ast
import base64
from common import *


def build():
    original = read(ROOT/'experiments/2026-10-12_v110-baseline-resume/campaign.json')
    restored = read(ROOT/'experiments/2026-10-13_h4-submission-restore/verification.json')
    submission_plan = read(ROOT/'experiments/2026-10-13_submission-improvement-plan/validation_plan.json')
    assert restored['zip_sha256'] == submission_plan['h4_final_zip']['sha256']
    zip_path=ROOT/restored['zip_path']
    assert sha(zip_path)==restored['zip_sha256'] and zip_path.stat().st_size==15433
    assert sha(Path(restored['desktop_path']))==restored['zip_sha256']
    frozen=read(FROZEN/'bundle_manifest.json')
    assert sha(FROZEN/'bundle_manifest.json')==original['bundle_manifest_sha256']
    assert frozen['runtime_sha256']==original['runtime_sha256']
    helpers={Path(n).name:(FROZEN/n).read_text() for n in frozen['files'] if n.startswith('helpers/')}
    for name in ('validate_seeded.py','candidate_agent.py','static_mask.py','probe_h4.py'):
        helpers[name]=(HERE/name).read_text()
    assert sha(HERE/'candidate_agent.py')==original['variants_sha256']['candidate_agent.py']
    assert sha(HERE/'static_mask.py')==original['variants_sha256']['static_mask.py']
    schedule=[]
    for card in submission_plan['h4_final_zip']['validation_cards']:
        is_l50=card['opponent']=='L50_static_mask'
        schedule.append(dict(condition='H4_L50' if is_l50 else 'H4_BenchMark',agent='FinalH4',
            opponent='SubmissionAgent' if is_l50 else 'Agents/BenchMark',color=card['color'],seed=card['seed']))
    assert len(schedule)==4 and schedule[0]['color']=='Red' and schedule[0]['opponent']=='Agents/BenchMark'
    jobs=[dict(job=i,name=f'job{i:02d}',slug=f'defence-ai{243+i}',version=1,
        notebook=f'kaggle_nb/notebooks/h4_final_zip_resume_j{i:02d}.ipynb',run_prefix=f'h4_final_zip_resume_j{i:02d}_',
        schedule=schedule[:1] if i==1 else schedule[1:],requires=[] if i==1 else [1],timeout_seconds=14400)
        for i in (1,2)]
    campaign={k:v for k,v in original.items() if k not in ('jobs','reuse_proof_sha256')}
    campaign.update(campaign_id='h4_final_zip_resume_v110_20261013',planned_matches=4,seeds=[26101301],
        jobs=jobs,max_parallel=1,monitor_hours=4,reused_matches=0,new_planned_matches=4,
        historical_known_match_failures=1,excluded_partial_completed_matches=15,
        preimplementation_commit='1bbebd5',preregistration_commit='1bbebd5',
        performance_samples_added=0,primary='final ZIP compatibility only; no score adoption',secondary=None,
        independent_seed_units=0,submitted=False,public_server_verified=False,
        h4_zip_name=zip_path.name,h4_zip_path=restored['zip_path'],desktop_zip_path=restored['desktop_path'],
        h4_zip_sha256=restored['zip_sha256'],h4_zip_bytes=restored['zip_bytes'],
        h4_files=restored['source_files_sha256'],h4_files_sha256=restored['source_files_sha256'],
        source_proof_path='experiments/2026-10-13_submission-improvement-plan/verification.json',
        source_proof_sha256=sha(ROOT/'experiments/2026-10-13_submission-improvement-plan/verification.json'),
        source_proof_status='submission_and_improvement_plan_static_verified',
        helpers_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in helpers.items()},
        notebook_status='complete after all assigned final ZIP raw checks')
    save(HERE/'campaign.json',campaign)
    templates=read(HERE/'notebook_templates.json')['cells']
    encoded=base64.b64encode(zip_path.read_bytes()).decode('ascii')
    notebook_hashes={}
    for job in jobs:
        first=f'SPEC = {campaign!r}\nJOB = {job!r}\nHELPER_FILES = {helpers!r}\nH4_ZIP_BASE64 = {encoded!r}\n'+templates['first']
        cells=[first,*[templates[n] for n in ('second','third','fourth')]]
        for content in cells:ast.parse(content)
        notebook=dict(nbformat=4,nbformat_minor=5,
            metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3'),language_info=dict(name='python',version='3.10')),
            cells=[dict(cell_type='code',id=f'cell-{i+1}',metadata={},execution_count=None,outputs=[],source=s) for i,s in enumerate(cells)])
        path=ROOT/job['notebook'];save(path,notebook);notebook_hashes[job['notebook']]=sha(path)
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),notebooks_sha256=notebook_hashes,
        source_bundle_manifest_sha256=campaign['bundle_manifest_sha256'],helper_sha256=campaign['helpers_sha256'],
        sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},native_execution_performed=False,planned_matches=4,
        notebook_templates_sha256=sha(HERE/'notebook_templates.json'),h4_zip_sha256=campaign['h4_zip_sha256']))
    print('Generated exact H4 ZIP offline notebooks: first1 / gated remaining3; no native execution or POST.')


if __name__=='__main__':
    build()
