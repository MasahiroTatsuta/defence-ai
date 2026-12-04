"""G2H 実ZIP7：全API原票、全カード、公式制限、NN行動の厳密再生、規則の全行再計算（s1_check → g2_verify：S1・P1/D2・W1・W2・Q1・E1・Q2・L1（切り替え0秒のL2）・S3(a)・G2H）、
提出用ZIPの再現・展開をHostで独立検査する（G2探索の verify.py から、相手を H4・BenchMark・C0・自己対戦にし、提出用ZIPの照合を足したもの。S3実ZIP7の verify.py と同じ作法）。"""
import ast,hashlib,json,lzma,math,statistics,sys
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from stage import PHASE
import make_plan
from bootstrap_control import total
from recover import codes
sys.path.insert(0,str(HERE/'helpers'))
from check_result import check
from s1_check import verify as s1_check
ARM_FLAGS=next(ast.literal_eval(n.value) for n in ast.parse((HERE/'helpers/s1_probe.py').read_text()).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id',None)=='ARM_FLAGS')
MIB=1024**2
SLOW=('B26','A25')


def same_probe_report(host,saved):
    assert host.keys()==saved.keys()
    for key in host:
        if key in ('max_body_conversion_error','max_actual_last_action_error'):
            # S2・D2探索で確認したとおり、HostのmacOSとKaggleのLinuxでは三角関数の丸めが数ulp違う（S3探索の verify.py と同じ許容）
            gap=2e-12+1e-14 if key=='max_body_conversion_error' else 1e-14
            assert math.isfinite(host[key]) and math.isfinite(saved[key]) and abs(host[key]-saved[key])<=gap
            limit=2e-11 if key=='max_body_conversion_error' else 5e-7
            assert 0<=host[key]<limit and 0<=saved[key]<limit
        else:assert host[key]==saved[key],key


def verify_case(dest,card,fixed):
    d=Path(dest);assert read(d/'card.json')==card;cfg=fixed['config']
    assert read(d/'initial_config.json')['manager']['seed']==card['seed']
    c=check(d,card);assert c==read(d/'check.json')
    p=s1_check(d);same_probe_report(p,read(d/'s1_check.json'))
    r=p['rules'];assert r is not None and r['rows']==p['records']
    family='S3' if cfg['base']=='S3G' else 'L1'
    assert r['p1_records']==p['records'] and r['invalid']==0  # D2の担当の評価の例外0
    assert r['w1_records']==p['records'] and r['w1_invalid']==0 and r['n1_records']==0
    assert r['w2_records']==p['records'] and r['w2_invalid']==0 and r['q1_records']==p['records'] and r['q1_invalid']==0
    assert r['l1_records']==p['records'] and r['l1_invalid']==0  # 守り役（L1、S3系統は切り替え0秒のL2）の評価の例外0
    if family=='S3':
        assert r['l2_applied_before_switch']==0 and r['e1_records']==p['records'] and r['e1_invalid']==0 and r['q2_records']==p['records'] and r['q2_invalid']==0
        assert r['s3_records']==p['records'] and r['s3_invalid']==0
    assert card['variant']=='G2H'==cfg['cand'] and family=='S3'
    assert r['g2_records']==p['records'] and r['g2_invalid']==0  # G2Hの評価の例外0
    arm=fixed['G2']['arms']['G2H'];manifest=read(d/'s1_probe_manifest.json')
    assert manifest['status']=='closed' and manifest['Agent_Source_bytes_changed'] is False and manifest['extra_NN_calls']==0 and manifest['records']>0
    assert manifest['RNG_checks']==manifest['records'] and len(manifest['modules'])==(2 if card['opponent']=='self' else 1)  # 自己対戦は両陣営とも提出用ZIPの展開物
    for v in manifest['modules'].values():
        assert v['Agent_source_SHA256']==arm['members_sha256']['R8ContestPyAgentSample01.py'] and v['S1'] is True and v['strikers']==arm['strikers']==1
        assert v['arm_flags']=={k:arm['flags'].get(k) for k in ARM_FLAGS}
    stream=read(d/'stream_manifest.json');h=hashlib.sha256();size=0;count=0;header=None;cold=0
    with lzma.open(d/'calls.jsonl.xz','rb') as f:
        for line in f:
            h.update(line);size+=len(line);count+=1;row=json.loads(line)
            if row['kind']=='header':header=row
            if row['kind']=='step':
                cold+=row['cold']
                if row['neural']:assert row['mask']['restored']
    assert header and cold==sum(x['neural'] for x in header['factories'])
    neural={x['module'] for x in header['factories'] if x['neural']}
    # NNはこちらと、相手がNNを持つとき（C0＝R0系の学習Agent、自己対戦）の相手。H4・BenchMarkは規則のAgent（S3実ZIP7の実記録と同じ）
    assert neural==({'SubmissionAgent','OpponentAgent'} if card['opponent'] in ('C0','self') else {'SubmissionAgent'}) and sum(x['neural'] for x in header['factories'])==len(neural)
    assert stream['completed'] and stream['uncompressed_sha256']==h.hexdigest() and stream['uncompressed_bytes']==size and stream['rows']==count
    replay=read(d/'replay.json');assert replay['status']=='passed' and replay['input_sha256']==sha(d/'calls.jsonl.xz') and replay['exact_policy_actions_NN_hidden_RNG']
    assert len(replay['proofs'])==2 and replay['proofs'][0]['output_sha256']==replay['proofs'][1]['output_sha256']
    assert total(d)<=4*MIB
    return c,p,total(d),read(d/'timing.json')['all_case_seconds']


def job_structure(job):
    """jobのカードが、make_planの7条件（H4赤/青、BenchMark赤/青、C0赤/青、自己対戦赤）を予約seedで並べたもの（先頭1戦＋残り6戦）に一致する"""
    cards=make_plan.cards(read(HERE/'g2_seed_binding.json')['reserved_ranges']['actual_zip7'])
    want={'actual_ZIP_0':cards[:1],'actual_ZIP_1':cards[1:]}[job['id']]
    assert job['phase']==PHASE=='actual_ZIP' and job['cards']==want
    assert all(c['variant']=='G2H' and c['mode']=='normal' and c['phase']=='actual_ZIP' for c in job['cards'])
    return True


def verify(attempt):
    arc=attempt/'job01/recovered';inventory=read(arc/'inventory.json');job=read(attempt/'job.json');spec=read(attempt/'spec.json');fixed=read(HERE/'source_manifest.json');cfg=fixed['config']
    assert set(inventory)=={str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p.name!='inventory.json'}
    for n,pin in inventory.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
    assert {n[6:] for n in inventory if n.startswith('files/')}=={r.get('fileName') or r['fileNameNullable'] for r in read(arc/'output-list.json')}
    meta=read(arc/'metadata.json');assert read(arc/'status.json')['status']=='complete'
    assert meta['isPrivate'] and meta['currentVersionNumber']==1 and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
    assert codes(read(arc/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
    invs=list((arc/'files').rglob('evidence_inventory.json'));assert len(invs)==1;out=invs[0].parent;proof=read(invs[0])
    assert set(proof)=={str(p.relative_to(out)) for p in out.rglob('*') if p.is_file() and p.name!='evidence_inventory.json'}
    for n,pin in proof.items():assert sha(out/n)==pin['sha256'] and (out/n).stat().st_size==pin['bytes']
    assert read(out/'summary.json')['status']=='complete_pending_api_recovery' and read(out/'fixed_G2_Source_binding.json')==fixed
    environment=read(out/'environment.json');base=fixed['G2']['base']
    assert environment['distribution_version']=='1.2.0' and {n:v['sha256'] for n,v in environment['installed_wheels'].items()}==base['spec']['distribution']['wheels']
    checks=[];probes=[];sizes=[];times=[]
    for card in job['cards']:
        c,p,size,seconds=verify_case(out/'matches'/card['card_id'],card,fixed)
        checks.append(c);probes.append(p);sizes.append(size);times.append(seconds)
    job_structure(job)
    # Kaggle側で再現した提出用ZIPのSHA・bytes・全memberがHostのZIPと一致し、その展開物だけを自軍Agentにしたこと
    actual=read(HERE/'actual_zip.json');assert sha(HERE/actual['name'])==actual['zip_sha256'] and (HERE/actual['name']).stat().st_size==actual['bytes']
    assert actual['members_sha256']==fixed['G2']['arms']['G2H']['members_sha256']
    binding=read(out/'actual_ZIP_binding.json')
    assert binding==dict(status='SubmissionAgent_extracted_from_actual_ZIP_bytes',zip_sha256=actual['zip_sha256'],bytes=actual['bytes'],members_sha256=actual['members_sha256'],zip_copied_to_output=False)
    assert total(attempt)<=job['all_raw_cap_bytes']
    return dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],
        inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inventory),raw_bytes=sum(p['bytes'] for p in inventory.values()),output_root=str(out),checks=checks,probes=probes,
        verified_matches=len(job['cards']),case_bytes=sizes,case_seconds=times,notebook_wall_seconds=read(out/'job_timing.json')['notebook_wall_seconds'],
        actual_zip_sha256=actual['zip_sha256'],actual_zip_bytes=actual['bytes'],SubmissionAgent_from_actual_ZIP_bytes=True,performance_samples_added=0)
