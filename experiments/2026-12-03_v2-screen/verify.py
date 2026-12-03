"""V2：全API原票、全カード、公式制限、Agent bytes（7腕の組み立てと提出ZIPの再現）、速攻型の相手（HS3・HK2）のbytes、NN行動の厳密再生（こちらと相手の2つ）、
合法入力のtraceをHostで独立検査する。規則の全行再計算（s1_check）は行わない（design.md 3章：較正と選び直しの診断）。"""
import base64,hashlib,json,lzma,sys
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from stage import PHASE,JOBS
from bootstrap_control import total
from recover import codes
sys.path.insert(0,str(HERE/'helpers'))
from check_result import check
import ast
# s1_probe.py の ARM_FLAGS（Kaggle側の外部traceが記録する腕の定数の名前）をHostでもそのまま読む（codec をHostで読み込まない）
ARM_FLAGS=next(ast.literal_eval(n.value) for n in ast.parse((HERE/'helpers/s1_probe.py').read_text()).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id',None)=='ARM_FLAGS')
MIB=1024**2
ARMS=('R0','S1a','Q1','E1','S3','L1','S3G')
OPPONENTS=('HS3','HK2')


def opponent_agent_config(d,card):
    """こちらと相手の色のAgentのモデル名を、試合の記録（AgentConfigDispatcher）から取り、それぞれの設定を返す"""
    f=read(d/'initial_config.json')['factory']['Agent']
    detail,=read(d/'0/validation_results.json')['details'].values();disp=detail['config']['AgentConfigDispatcher']
    other='Blue' if card['color']=='Red' else 'Red'
    mine={e['model'] for e in disp[card['color']+'Agents']['elements']};theirs={e['model'] for e in disp[other+'Agents']['elements']}
    assert len(mine)==len(theirs)==1 and mine!=theirs
    return f[theirs.pop()],f[mine.pop()]


def verify_case(dest,card,fixed):
    d=Path(dest);assert read(d/'card.json')==card
    assert read(d/'initial_config.json')['manager']['seed']==card['seed']
    c=check(d,card);assert c==read(d/'check.json')
    # 相手：この試合で組んだ相手のmemberのSHAが、カードの相手（HS3・HK2）の固定値と一致する。相手もR0系のAgent（同じ設定）
    assert read(d/'opponent_binding.json')==dict(opponent=card['opponent'],members_sha256=fixed['V2']['opponents'][card['opponent']]['members_sha256']),(card['card_id'],'opponent bytes')
    theirs,own=opponent_agent_config(d,card)
    assert 'accelTable' in own['config'] and theirs['config']==own['config'] and {theirs['class'],own['class']}=={'Agent_0','Agent_1'}
    # こちら側：記録の外部traceの、Agent本体のSHA・S1の有無・腕の定数が、凍結した腕と一致する
    arm=fixed['V2']['arms'][card['variant']];manifest=read(d/'s1_probe_manifest.json')
    assert manifest['status']=='closed' and manifest['Agent_Source_bytes_changed'] is False and manifest['extra_NN_calls']==0 and manifest['records']>0
    assert manifest['RNG_checks']==manifest['records'] and len(manifest['modules'])==1
    v,=manifest['modules'].values()
    assert v['Agent_source_SHA256']==arm['members_sha256']['R8ContestPyAgentSample01.py']
    if card['variant']=='R0':assert v['S1'] is False and v['strikers'] is None and v['arm_flags'] is None
    else:assert v['S1'] is True and v['strikers']==arm['strikers']==1 and v['arm_flags']=={k:arm['flags'].get(k) for k in ARM_FLAGS}
    stream=read(d/'stream_manifest.json');h=hashlib.sha256();size=0;count=0;header=None;cold=0
    with lzma.open(d/'calls.jsonl.xz','rb') as f:
        for line in f:
            h.update(line);size+=len(line);count+=1;r=json.loads(line)
            if r['kind']=='header':header=r
            if r['kind']=='step':
                cold+=r['cold']
                if r['neural']:assert r['mask']['restored']
    assert header and cold==sum(x['neural'] for x in header['factories'])
    assert sum(x['neural'] for x in header['factories'])==2 and {x['module'] for x in header['factories'] if x['neural']}=={'SubmissionAgent','OpponentAgent'}  # NNはこちらと相手の2つ
    assert stream['completed'] and stream['uncompressed_sha256']==h.hexdigest() and stream['uncompressed_bytes']==size and stream['rows']==count
    replay=read(d/'replay.json');assert replay['status']=='passed' and replay['input_sha256']==sha(d/'calls.jsonl.xz') and replay['exact_policy_actions_NN_hidden_RNG']
    assert len(replay['proofs'])==2 and replay['proofs'][0]['output_sha256']==replay['proofs'][1]['output_sha256']
    assert total(d)<=4*MIB
    return c,manifest['records'],total(d),read(d/'timing.json')['all_case_seconds']


def job_structure(job):
    """jobの28戦が、unit（＝job）のseed × 7腕 × 2相手 × 2色に一致し、seedは予約どおり"""
    binding=read(HERE/'v2_seed_binding.json')['reserved_ranges'];j=job['index'];s=binding[PHASE][j]
    assert job['phase']==PHASE and job['id']=='%s_%d'%(PHASE,j) and job['units']==[j] and len(job['cards'])==28 and 0<=j<JOBS
    assert job['seeds']==[dict(unit=j,s=s)]
    expected={('W',j,'S',s,o,c,v) for o in OPPONENTS for c in ('Red','Blue') for v in ARMS}
    got=[(c['block'],c['unit'],c['slot'],c['seed'],c['opponent'],c['color'],c['variant']) for c in job['cards']]
    assert set(got)==expected and len(got)==len(set(got))==28
    assert all(c['mode']=='normal' and c['phase']==PHASE and c['job']==j for c in job['cards']) and len({c['card_id'] for c in job['cards']})==28
    return True


def verify(attempt):
    arc=attempt/'job01/recovered';inventory=read(arc/'inventory.json');job=read(attempt/'job.json');spec=read(attempt/'spec.json');fixed=read(HERE/'source_manifest.json')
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
    assert read(out/'summary.json')['status']=='complete_pending_api_recovery' and read(out/'fixed_V2_Source_binding.json')==fixed
    environment=read(out/'environment.json');base=fixed['V2']['base']
    assert environment['distribution_version']=='1.2.0' and {n:v['sha256'] for n,v in environment['installed_wheels'].items()}==base['spec']['distribution']['wheels']
    # 腕の組み立て：全memberのSHAが凍結どおり、公開に出した5腕は提出ZIPと同じbytesに作り直せた。相手HS3もS3の提出ZIPと同じbytes
    b=read(out/'arm_bindings.json');assert b['status']=='arms_and_hunters_assembled_and_bound' and b['zip_copied_to_output'] is False and set(b['arms'])==set(ARMS)
    for arm,x in b['arms'].items():
        a=fixed['V2']['arms'][arm];assert x['members_sha256']==a['members_sha256'] and x['submitted']==a['submitted'] and x['zip_sha256']==a['zip_sha256']
        if a['submitted']:assert x['rebuilt_equals_submitted_zip'] is True and x['rebuilt_zip_sha256']==a['zip_sha256']
    assert b['HS3_rebuilt_zip_sha256']==fixed['V2']['opponents']['HS3']['zip_sha256']==fixed['V2']['arms']['S3']['zip_sha256']
    checks=[];records=[];sizes=[];times=[]
    for card in job['cards']:
        c,n,size,seconds=verify_case(out/'matches'/card['card_id'],card,fixed)
        checks.append(c);records.append(n);sizes.append(size);times.append(seconds)
    job_structure(job)
    assert total(attempt)<=job['all_raw_cap_bytes']
    return dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],
        inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inventory),raw_bytes=sum(p['bytes'] for p in inventory.values()),output_root=str(out),checks=checks,probe_records=records,
        verified_matches=len(job['cards']),case_bytes=sizes,case_seconds=times,notebook_wall_seconds=read(out/'job_timing.json')['notebook_wall_seconds'],performance_samples_added=0)
