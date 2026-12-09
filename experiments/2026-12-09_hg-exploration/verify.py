"""HG 探索・独立追試：全API原票、全カード、公式制限、Agent bytes（土台 L2〈提出ZIPの再現〉・候補 HGL の組み立て）、
相手のbytes（速攻型 HS3・HK2、BMR、B26・A25、H の土台 L2）と相手Agentの設定、NN行動の厳密再生（相手がNNを持つ試合はこちらと相手の2つ）、
規則の全行再計算（s1_check → L2 は l2_verify（切り替え630秒）、HGL は hg_verify〈機体ごとの引き金の再計算、働いている行の早い L1 と守り役の高度保持〉
→ l2_verify のL2）をHostで独立検査する。RC追試の verify.py の腕の組と規則の集計を L2・HGL に替えたもの。
先頭jobは、GブロックのHGLの試合（20戦）で仕組みの確認 (a)〜(c)（judge.mechanism_check、design.md 3〜4章）を満たすことも求める（nativeの代わり）。"""
import ast,base64,hashlib,json,lzma,math,sys,zipfile
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from stage import PHASE,JOBS
from bootstrap_control import total
from recover import codes
sys.path.insert(0,str(HERE/'helpers'))
from check_result import check
from s1_check import verify as s1_check
# s1_probe.py の ARM_FLAGS（Kaggle側の外部traceが記録する腕の定数の名前）をHostでもそのまま読む（codec をHostで読み込まない）
ARM_FLAGS=next(ast.literal_eval(n.value) for n in ast.parse((HERE/'helpers/s1_probe.py').read_text()).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id',None)=='ARM_FLAGS')
MIB=1024**2
BASE,CAND='L2','HGL'
HUNTERS=('HS3','HK2')
SLOW=('B26','A25')
OPPONENTS=HUNTERS+('BMR',)+SLOW
sys.path.insert(0,str(ROOT/'experiments/2026-12-08_hg-design'))
import judge as hg_judge   # 仕組みの確認の閾値と判定（design.md 3章、SHA は analyze.py が固定）


def mechanism_values(g_rules):
    """GブロックのHGLの試合の規則の集計（hg_verify.check_match の値）の並び [(相手, rules)] から、judge.mechanism_check へ渡す3つの値（design.md 3章）。
    (a) 速攻型（HS3・HK2）の試合のうち引き金が働いた割合、(b) 引き金が働いた試合（5相手）の高度保持の行の1試合平均（働いた試合が無ければ0）、
    (c) その試合の、引き金の時刻＋180秒以降の高度保持の行の守り役の高度の中央値（行が無ければ None）。"""
    for o,r in g_rules:
        assert o in OPPONENTS and isinstance(r['hg_triggered'],bool) and type(r['g2_applied']) is int and r['g2_applied']>=0,(o,r.get('hg_triggered'),r.get('g2_applied'))
        assert isinstance(r['hold_altitudes_after_trigger_180'],list) and all(type(a) in (int,float) and math.isfinite(a) for a in r['hold_altitudes_after_trigger_180'])
        assert r['hg_triggered'] or (r['g2_applied']==0 and not r['hold_altitudes_after_trigger_180'])
    hunters=[r for o,r in g_rules if o in HUNTERS];triggered=[r for o,r in g_rules if r['hg_triggered']]
    if not hunters:raise ValueError('no hunter matches')
    alts=sorted(a for r in triggered for a in r['hold_altitudes_after_trigger_180'])
    median=None
    if alts:
        k=len(alts)//2;median=float(alts[k]) if len(alts)%2 else (alts[k-1]+alts[k])/2.0
    return dict(hunter_trigger_rate=sum(bool(r['hg_triggered']) for r in hunters)/len(hunters),
                hold_rows_per_triggered=(sum(r['g2_applied'] for r in triggered)/len(triggered)) if triggered else 0.0,hold_altitude_median_m=median)


def same_probe_report(host,saved):
    """Hostの再計算とKaggle側の s1_check.json の一致（G2探索・V3の verify.py と同じ許容：三角関数の丸めのmacOS/Linux差）"""
    assert host.keys()==saved.keys()
    for key in host:
        if key in ('max_body_conversion_error','max_actual_last_action_error'):
            gap=2e-12+1e-14 if key=='max_body_conversion_error' else 1e-14
            assert math.isfinite(host[key]) and math.isfinite(saved[key]) and abs(host[key]-saved[key])<=gap
            limit=2e-11 if key=='max_body_conversion_error' else 5e-7
            assert 0<=host[key]<limit and 0<=saved[key]<limit
        else:assert host[key]==saved[key],key


def agent_configs(d,card):
    """こちらと相手の色のAgentのモデル名を、試合の記録（AgentConfigDispatcher）から取り、それぞれの設定を返す（G2探索・V3の verify.py と同じ）"""
    f=read(d/'initial_config.json')['factory']['Agent']
    detail,=read(d/'0/validation_results.json')['details'].values();disp=detail['config']['AgentConfigDispatcher']
    other='Blue' if card['color']=='Red' else 'Red'
    mine={e['model'] for e in disp[card['color']+'Agents']['elements']};theirs={e['model'] for e in disp[other+'Agents']['elements']}
    assert len(mine)==len(theirs)==1 and mine!=theirs
    return f[theirs.pop()],f[mine.pop()]


def expected_bmr_config():
    """配布BenchMarkの config.json と、BMRの args.json の置き換え bytes から、相手Agentの設定 dict を作る（V3の verify.py と同じ）"""
    over=read(HERE/'hg_opponents.json')['overrides']['BMR']
    with zipfile.ZipFile(ROOT/'zip_data/simulator_dist_v1.2.0.zip') as z:config=z.read('Agents/BenchMark/config.json');args=z.read('Agents/BenchMark/args.json')
    assert set(over)=={'args.json'}
    args=base64.b64decode(over['args.json']['b64'])
    return json.loads(config)[json.loads(args)['type']]


def opponent_pins(card,fixed):
    o=card['opponent']
    if o in SLOW:return fixed['HG']['base']['spec']['bindings']['opponents'][o]['members_sha256']
    if o in HUNTERS:return fixed['HG']['opponents'][o]['members_sha256']
    if o=='BMR':return read(HERE/'hg_opponents.json')['members_sha256']['BMR']
    assert o==BASE and card['block']=='H' and card['variant']==CAND
    return fixed['HG']['arms'][o]['members_sha256']


def rule_checks(variant,p):
    """腕ごとの規則の全行再計算の集計：どの規則も全行で評価され、評価の例外は0。L2・HGL とも土台は L2（D2・W1・W2・Q1・切り替え630秒の守り役）。
    どちらの腕も E1 以降の手順（e1・q2・s3・t1・ev1・e2・evf・pd・rc）の集計は無い。HGL は hg の記録が全行にあり（hg_verify が評価の例外を違反にする）、
    働いている行にだけ g2 の記録があり（G2H の規則、評価の例外・合法入力の欠けは0）。L2 は hg・g2 の記録が無い（数えが0）。"""
    r=p['rules'];n=p['records'];assert r is not None and r['rows']==n and n>0
    assert r['p1_records']==n and r['invalid']==0  # D2の担当
    assert r['w1_records']==n and r['w1_invalid']==0 and r['n1_records']==0
    assert r['w2_records']==n and r['w2_invalid']==0 and r['q1_records']==n and r['q1_invalid']==0
    assert r['l1_records']==n and r['l1_invalid']==0 and r['l2_applied_before_switch']==0  # 守り役（切り替え630秒。HGL は早い行を切り替え前の形へ戻した後）
    other=('e1_','q2_','s3_','t1_','ev1_','e2_','evf_','pd_','rc_');assert not any(k.startswith(other) for k in r),sorted(k for k in r if k.startswith(other))
    if variant==CAND:
        assert r['hg_records']==n and r['g2_records']==r['hg_active_rows'] and r['g2_invalid']==0 and r['g2_other']==0
        assert r['hg_before_switch_active_rows']<=r['hg_active_rows'] and r['hg_fighters']>=1 and isinstance(r['hg_triggered'],bool)
        assert r['g2_applied']<=r['g2_records'] and len(r['hold_altitudes_after_trigger_180'])<=r['g2_applied'] and r['hg_triggered']==(r['hg_active_rows']>0)
    else:assert variant==BASE and r['hg_records']==r['hg_active_rows']==r['g2_records']==r['g2_applied']==0 and r['hg_triggered'] is False and r['hold_altitudes_after_trigger_180']==[]  # L2 は hg・g2 の記録が無い（hg_verify の L2 は数え0）
    return True


def verify_case(dest,card,fixed):
    d=Path(dest);assert read(d/'card.json')==card
    assert read(d/'initial_config.json')['manager']['seed']==card['seed']
    c=check(d,card);assert c==read(d/'check.json')
    # 相手のbytes：Kaggle側で組んだ相手の全memberのSHAが、カードの相手の凍結bytesと一致する
    assert read(d/'opponent_binding.json')==dict(opponent=card['opponent'],members_sha256=opponent_pins(card,fixed)),(card['card_id'],'opponent bytes')
    theirs,own=agent_configs(d,card)
    assert 'accelTable' in own['config']  # こちら側は R0系のAgent
    if card['opponent']=='BMR':
        assert theirs['config']==expected_bmr_config(),(card['card_id'],'opponent config')
    else:
        assert theirs['config']==own['config'] and {theirs['class'],own['class']}=={'Agent_0','Agent_1'}  # 相手もR0系（NNを持つ）
    # 規則の全行再計算：Hostで s1_check を独立に実行し、Kaggle側の s1_check.json と一致する
    p=s1_check(d);same_probe_report(p,read(d/'s1_check.json'));rule_checks(card['variant'],p)
    # こちら側：記録の外部traceの、Agent本体のSHA・S1の有無・腕の定数が、凍結した腕と一致する
    arm=fixed['HG']['arms'][card['variant']];manifest=read(d/'s1_probe_manifest.json')
    assert manifest['status']=='closed' and manifest['Agent_Source_bytes_changed'] is False and manifest['extra_NN_calls']==0 and manifest['records']>0
    assert manifest['RNG_checks']==manifest['records'] and len(manifest['modules'])==1
    v,=manifest['modules'].values()
    assert v['Agent_source_SHA256']==arm['members_sha256']['R8ContestPyAgentSample01.py']
    assert v['S1'] is True and v['strikers']==arm['strikers']==1 and v['arm_flags']=={k:arm['flags'].get(k) for k in ARM_FLAGS}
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
    if card['opponent']=='BMR':assert sum(x['neural'] for x in header['factories'])==1 and neural=={'SubmissionAgent'}  # BenchMarkはNNを持たない
    else:assert sum(x['neural'] for x in header['factories'])==2 and neural=={'SubmissionAgent','OpponentAgent'}  # NNはこちらと相手の2つ
    assert stream['completed'] and stream['uncompressed_sha256']==h.hexdigest() and stream['uncompressed_bytes']==size and stream['rows']==count
    replay=read(d/'replay.json');assert replay['status']=='passed' and replay['input_sha256']==sha(d/'calls.jsonl.xz') and replay['exact_policy_actions_NN_hidden_RNG']
    assert len(replay['proofs'])==2 and replay['proofs'][0]['output_sha256']==replay['proofs'][1]['output_sha256']
    assert total(d)<=4*MIB
    return c,p,total(d),read(d/'timing.json')['all_case_seconds']


def job_structure(job):
    """jobの44戦が、2つのunit（各22戦）に一致し、seedは予約どおり（make_plan.py と同じ組を独立に書く）"""
    binding=read(HERE/'hg_seed_binding.json')['reserved_ranges'];j=job['index'];units=[2*j,2*j+1];s=binding[PHASE]
    assert job['phase']==PHASE and job['id']=='%s_%d'%(PHASE,j) and job['units']==units and len(job['cards'])==44 and 0<=j<JOBS
    assert job['seeds']==[dict(unit=u,s=s[u]) for u in units]
    expected=set()
    for u in units:
        expected|={('G',u,'S',s[u],o,c,v) for o in OPPONENTS for c in ('Red','Blue') for v in (BASE,CAND)}
        expected|={('H',u,'S',s[u],BASE,c,CAND) for c in ('Red','Blue')}
    got=[(c['block'],c['unit'],c['slot'],c['seed'],c['opponent'],c['color'],c['variant']) for c in job['cards']]
    assert set(got)==expected and len(got)==len(set(got))==44
    assert all(c['mode']=='normal' and c['phase']==PHASE and c['job']==j for c in job['cards']) and len({c['card_id'] for c in job['cards']})==44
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
    assert read(out/'summary.json')['status']=='complete_pending_api_recovery' and read(out/'fixed_HG_Source_binding.json')==fixed
    assert read(out/'hg_opponents.json')==read(HERE/'hg_opponents.json')
    environment=read(out/'environment.json');base=fixed['HG']['base']
    assert environment['distribution_version']=='1.2.0' and {n:v['sha256'] for n,v in environment['installed_wheels'].items()}==base['spec']['distribution']['wheels']
    # 腕の組み立て：全memberのSHAが凍結どおり、提出ZIPの L2 は提出ZIPと同じbytesに作り直せた
    b=read(out/'arm_bindings.json');assert b['status']=='arms_and_opponents_assembled_and_bound' and b['zip_copied_to_output'] is False and set(b['arms'])=={BASE,CAND}
    for arm,x in b['arms'].items():
        a=fixed['HG']['arms'][arm];assert x['members_sha256']==a['members_sha256'] and x['submitted']==a['submitted'] and x['zip_sha256']==a['zip_sha256']
        if a['submitted']:assert x['rebuilt_equals_submitted_zip'] is True and x['rebuilt_zip_sha256']==a['zip_sha256']
    assert fixed['HG']['arms'][BASE]['submitted'] is True and fixed['HG']['arms'][CAND]['submitted'] is False
    checks=[];probes=[];sizes=[];times=[]
    for card in job['cards']:
        c,p,size,seconds=verify_case(out/'matches'/card['card_id'],card,fixed)
        checks.append(c);probes.append(p);sizes.append(size);times.append(seconds)
    job_structure(job)
    # 先頭jobはnativeの代わり（design.md 4章）：GブロックのHGLの20試合で、仕組みの確認 (a)〜(c) を満たす（(a) は速攻型の8試合のうち5試合以上＝.60以上）
    if job['index']==0:
        g=[(card['opponent'],p['rules']) for p,card in zip(probes,job['cards']) if card['variant']==CAND and card['block']=='G'];assert len(g)==20
        parts=hg_judge.mechanism_check(mechanism_values(g));assert all(parts.values()),(parts,mechanism_values(g))
    assert total(attempt)<=job['all_raw_cap_bytes']
    return dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],
        inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inventory),raw_bytes=sum(p['bytes'] for p in inventory.values()),output_root=str(out),checks=checks,
        probes=probes,verified_matches=len(job['cards']),case_bytes=sizes,case_seconds=times,notebook_wall_seconds=read(out/'job_timing.json')['notebook_wall_seconds'],performance_samples_added=0)
