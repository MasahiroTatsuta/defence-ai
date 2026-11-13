import ast,base64,gzip,hashlib,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
PARENT=ROOT/'experiments/2026-11-06_v120-native-source'


def template(name):
    t=ast.parse((PARENT/'build.py').read_text())
    return next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id==name for x in n.targets))


def freeze():
    assert read(HERE/'local_checks.json')['status']=='passed' and read(HERE/'seed_binding.json')['status']=='audited_reserved'
    original=read(PARENT/'source_manifest.json');assert sha(PARENT/'v120_native_source.zip')==original['source_sha256']
    names=['d1_worker.py','d1_replay.py','stage_io.py','measurement_context.py','projection.py','instrument.py','d1_probe.py','d1_check.py']
    data={n:(HERE/'helpers'/n).read_bytes() for n in names}
    spec=dict(base_Source_sha256=original['source_sha256'],new_seed_binding_sha256=sha(HERE/'seed_binding.json'),clock=read(HERE/'clock.json'),protocol_sha256=sha(HERE/'protocol.json'))
    data['d1_spec.json']=(json.dumps(spec,indent=2)+'\n').encode()
    p=HERE/'d1_native_source.zip'
    with zipfile.ZipFile(p,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(data.items()):z.writestr(n,b)
    save(HERE/'source_manifest.json',dict(status='frozen_before_native',sha256=sha(p),bytes=p.stat().st_size,members={n:hashlib.sha256(b).hexdigest() for n,b in data.items()},base=original))
    jobs=[dict(id='source',phase='source',requires=[],cards=[],session_seconds=600,all_raw_cap_bytes=16*1024**2)]
    seeds=read(HERE/'seed_binding.json')['reserved_ranges']['native']
    for i,(opp,col) in enumerate([('B26','Red'),('B26','Blue'),('A25','Red'),('A25','Blue')]):
        bid='native_%03d'%(i+1)
        cards=[dict(card_id=bid+'_'+mode,block_id=bid,phase='native',variant='R0',opponent=opp,color=col,seed=seeds[i],mode=mode) for mode in ('normal','measured')]
        jobs.append(dict(id=bid,phase='native',requires=['source'] if i==0 else ['native_001'],cards=cards,session_seconds=14400,all_raw_cap_bytes=64*1024**2,output_cap_bytes=48*1024**2,replay_seconds_each=600))
    save(HERE/'plan.json',dict(jobs=jobs,source_sha256=sha(p),performance_samples_added=0))


def notebook(job,dest):
    source=read(HERE/'source_manifest.json');base=source['base'];spec=dict(base['spec'])
    if job['phase']=='source':
        b64=base64.b64encode((HERE/'d1_native_source.zip').read_bytes()).decode()
        cells=["import base64,hashlib,json\nfrom pathlib import Path\nb=base64.b64decode("+repr(b64)+")\nassert hashlib.sha256(b).hexdigest()=="+repr(source['sha256'])+"\np=Path('/kaggle/working/d1_native_source.zip');p.write_bytes(b)\n",'manifest='+repr(source)+"\nPath('/kaggle/working/d1_source_manifest.json').write_text(json.dumps(manifest,indent=2)+'\\n')\n", "assert p.stat().st_size==manifest['bytes']\n", "print('OUT D1 immutable Source complete; all API recovery pending',flush=True)\n"]
        spec.update(kernel_inputs=[],dataset_inputs=[])
    else:
        ref=read(HERE/'source_completion.json')['kernel_ref'];spec['kernel_inputs']=spec['kernel_inputs']+['masahirotatsuta/defence-ai531',ref]
        first=template('FIRST').replace("'v120n_'","'d1n_'")
        marker="assert SPEC==SOURCE['spec']"
        addition="""
hits=[p for p in find_inputs('/kaggle/input','d1_native_source.zip') if sha(p)==D1['sha256']];assert len(hits)==1
with zipfile.ZipFile(hits[0]) as z:
 assert set(z.namelist())==set(D1['members'])
 for n,h in D1['members'].items():
  assert Path(n).name==n and hashlib.sha256(z.read(n)).hexdigest()==h
  (HELPERS/n).write_bytes(z.read(n))
shutil.copytree(REPO/'SubmissionAgent',REPO/'BaseR0') if (REPO/'SubmissionAgent').exists() else None
"""
        # Extension installation must precede project; BaseR0 is created immediately afterwards.
        addition=addition.replace("shutil.copytree(REPO/'SubmissionAgent',REPO/'BaseR0') if (REPO/'SubmissionAgent').exists() else None\n",'')
        first=first.replace(marker,marker+addition)
        first=first.replace("project(JOB['cards'][0]['variant'])","project('R0')\nshutil.copytree(REPO/'SubmissionAgent',REPO/'BaseR0')")
        begin=first.index("op=SPEC['bindings']['opponents']['B26'];");end=first.index("state['status']='inputs_checked'",begin)
        first=first[:begin]+"from projection import opponent\n"+first[end:]
        extension=read(ROOT/'experiments/2026-11-06_v120-resource-performance/extension_spec.json')
        payload=dict(JOB=job,CLOCK=read(HERE/'clock.json'),SOURCE=base,D1=source,EXTENSION=extension)
        packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
        third=template('THIRD').replace("project(card['variant']);dest=","project(card['variant']);opponent('/kaggle/input',REPO,SOURCE,EXTENSION,card['opponent']);dest=")
        third=third.replace("native_worker.py","d1_worker.py").replace("'replay.py'","'d1_replay.py'").replace("'calls.jsonl.gz'","'calls.jsonl.xz'").replace('<=8*1024**2','<=16*1024**2')
        third=third.replace("project(card['variant']);opponent","began=time.monotonic();project(card['variant']);opponent")
        third=third.replace('  assert sum(',"  save(dest/'timing.json',dict(all_case_seconds=time.monotonic()-began))\n  assert sum(")
        third=third.replace("state['completed'].append(read(dest/'check.json'))", "run([PY,'-B',str(HELPERS/'d1_check.py'),str(dest)],dest/'probe_check.log',timeout=120,deadline=DEADLINE,cwd=REPO,env=e)\n  state['completed'].append(read(dest/'check.json'))")
        packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
        fourth=template('FOURTH').replace("state['status']='complete_pending_api_recovery'","save(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))\nstate['status']='complete_pending_api_recovery'")
        cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,template('SECOND'),third,fourth]
    for c in cells:ast.parse(c,feature_version=(3,10))
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
    save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id='d1-'+str(i),metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
    return spec


if __name__=='__main__':freeze()
