"""G2 探索・独立追試：全API原票、全カード、公式制限、Agent bytes（土台・候補の組み立て）、相手のbytes（速攻型・土台〈H〉・B26/A25）、
NN行動の厳密再生（こちらと相手の2つ）、規則の全行再計算（s1_check → g2_verify：S1・P1/D2・W1・W2・Q1・〈E1・Q2〉・L1/L2・〈S3(a)〉・G2H）をHostで独立検査する。
先頭jobは、候補の試合で仕組みの確認（design.md 4章：G2Hの差し替え行が平均40行以上、その180秒以降の守り役の高度の中央値10,000m以上）も満たす。"""
import ast,hashlib,json,lzma,math,statistics,sys
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from stage import PHASE,JOBS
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


def opponent_agent_config(d,card):
    """こちらと相手の色のAgentのモデル名を、試合の記録（AgentConfigDispatcher）から取り、それぞれの設定を返す（V2の verify.py と同じ）"""
    f=read(d/'initial_config.json')['factory']['Agent']
    detail,=read(d/'0/validation_results.json')['details'].values();disp=detail['config']['AgentConfigDispatcher']
    other='Blue' if card['color']=='Red' else 'Red'
    mine={e['model'] for e in disp[card['color']+'Agents']['elements']};theirs={e['model'] for e in disp[other+'Agents']['elements']}
    assert len(mine)==len(theirs)==1 and mine!=theirs
    return f[theirs.pop()],f[mine.pop()]


def opponent_pins(card,fixed):
    cfg=fixed['config'];o=card['opponent']
    if o in SLOW:return fixed['G2']['base']['spec']['bindings']['opponents'][o]['members_sha256']
    if o in cfg['hunters']:return fixed['G2']['opponents'][o]['members_sha256']
    assert o==cfg['base'] and card['block']=='H' and card['variant']==cfg['cand']
    return fixed['G2']['arms'][o]['members_sha256']


def verify_case(dest,card,fixed):
    d=Path(dest);assert read(d/'card.json')==card;cfg=fixed['config']
    assert read(d/'initial_config.json')['manager']['seed']==card['seed']
    c=check(d,card);assert c==read(d/'check.json')
    assert read(d/'opponent_binding.json')==dict(opponent=card['opponent'],members_sha256=opponent_pins(card,fixed)),(card['card_id'],'opponent bytes')
    theirs,own=opponent_agent_config(d,card)
    assert 'accelTable' in own['config'] and theirs['config']==own['config'] and {theirs['class'],own['class']}=={'Agent_0','Agent_1'}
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
    if card['variant']==cfg['cand']:assert r['g2_records']==p['records'] and r['g2_invalid']==0  # G2Hの評価の例外0
    else:assert r['g2_records']==0
    arm=fixed['G2']['arms'][card['variant']];manifest=read(d/'s1_probe_manifest.json')
    assert manifest['status']=='closed' and manifest['Agent_Source_bytes_changed'] is False and manifest['extra_NN_calls']==0 and manifest['records']>0
    assert manifest['RNG_checks']==manifest['records'] and len(manifest['modules'])==1
    v,=manifest['modules'].values()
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
    assert sum(x['neural'] for x in header['factories'])==2 and {x['module'] for x in header['factories'] if x['neural']}=={'SubmissionAgent','OpponentAgent'}  # NNはこちらと相手の2つ
    assert stream['completed'] and stream['uncompressed_sha256']==h.hexdigest() and stream['uncompressed_bytes']==size and stream['rows']==count
    replay=read(d/'replay.json');assert replay['status']=='passed' and replay['input_sha256']==sha(d/'calls.jsonl.xz') and replay['exact_policy_actions_NN_hidden_RNG']
    assert len(replay['proofs'])==2 and replay['proofs'][0]['output_sha256']==replay['proofs'][1]['output_sha256']
    assert total(d)<=4*MIB
    return c,p,total(d),read(d/'timing.json')['all_case_seconds']


def job_structure(job,cfg):
    """jobの36戦が、2つのunit（各18戦）に一致し、seedは予約どおり（make_plan.py と同じ組を独立に書く）"""
    binding=read(HERE/'g2_seed_binding.json')['reserved_ranges'];j=job['index'];units=[2*j,2*j+1]
    assert job['phase']==PHASE and job['id']=='%s_%d'%(PHASE,j) and job['units']==units and len(job['cards'])==36 and 0<=j<JOBS
    assert job['seeds']==[dict(unit=u,s=binding[PHASE+'_s'][u],u=binding[PHASE+'_u'][u]) for u in units]
    hunter_slots=('S',) if len(cfg['hunters'])==2 else ('S','U');expected=set()
    for u in units:
        seed=dict(S=binding[PHASE+'_s'][u],U=binding[PHASE+'_u'][u])
        expected|={('G',u,slot,seed[slot],o,c,v) for o in cfg['hunters'] for slot in hunter_slots for c in ('Red','Blue') for v in (cfg['base'],cfg['cand'])}
        expected|={('G',u,'S',seed['S'],o,c,v) for o in SLOW for c in ('Red','Blue') for v in (cfg['base'],cfg['cand'])}
        expected|={('H',u,'S',seed['S'],cfg['base'],c,cfg['cand']) for c in ('Red','Blue')}
    got=[(c['block'],c['unit'],c['slot'],c['seed'],c['opponent'],c['color'],c['variant']) for c in job['cards']]
    assert set(got)==expected and len(got)==len(set(got))==36
    assert all(c['mode']=='normal' and c['phase']==PHASE and c['job']==j for c in job['cards']) and len({c['card_id'] for c in job['cards']})==36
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
    b=read(out/'arm_bindings.json');assert b['status']=='arms_and_opponents_assembled_and_bound' and b['zip_copied_to_output'] is False and b['config']==cfg and set(b['arms'])=={cfg['base'],cfg['cand']}
    for arm,x in b['arms'].items():
        a=fixed['G2']['arms'][arm];assert x['members_sha256']==a['members_sha256'] and x['zip_sha256']==a['zip_sha256']
    checks=[];probes=[];sizes=[];times=[]
    for card in job['cards']:
        c,p,size,seconds=verify_case(out/'matches'/card['card_id'],card,fixed)
        checks.append(c);probes.append(p);sizes.append(size);times.append(seconds)
    job_structure(job,cfg)
    # 先頭jobはnativeの代わり（design.md 4章）：候補の試合（G 8戦＋H 2戦×2 unit）で、(1) G2Hの差し替えが平均40行以上、(2) そのうち180秒以降の守り役の高度の中央値が10,000m以上
    if job['index']==0:
        cand=[p['rules'] for p,card in zip(probes,job['cards']) if card['variant']==cfg['cand']];assert len(cand)==20
        rows=sum(r['g2_applied'] for r in cand);alts=[a for r in cand for a in r['g2_applied_altitudes_after_180s']]
        assert rows>=40*len(cand),rows
        assert alts and statistics.median(alts)>=10000.0,statistics.median(alts) if alts else None
    assert total(attempt)<=job['all_raw_cap_bytes']
    return dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],
        inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inventory),raw_bytes=sum(p['bytes'] for p in inventory.values()),output_root=str(out),checks=checks,probes=probes,
        verified_matches=len(job['cards']),case_bytes=sizes,case_seconds=times,notebook_wall_seconds=read(out/'job_timing.json')['notebook_wall_seconds'],performance_samples_added=0)
