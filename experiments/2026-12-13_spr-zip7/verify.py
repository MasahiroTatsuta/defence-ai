"""SPR 実ZIP7（LCD 実ZIP7 の verify.py の候補を SPR に替え、規則の集計 rule_checks を SPR の試験の verify.py と同じにしたもの）。以下は LCD 実ZIP7 の説明。
LCD 実ZIP7：全API原票、全カード、公式制限、提出用ZIPの再現・展開（自軍は提出用ZIPの展開物だけ）、相手（H4・BenchMark・C0・自己対戦）、NNの行動の再生、
規則の全行再計算（s1_check → lcd_verify〈RC → PD → HR → E2 → HG → L2 の検査器の連鎖〉と control の行の evf_verify）をHostで独立検査する。
LCD追試の verify.py の規則の集計（rule_checks）と実数の許容をそのまま使い、相手・カードの組・提出用ZIPの照合を LC実ZIP7（experiments/2026-12-10_lc-zip7）の verify.py と同じにしたもの。"""
import ast,base64,hashlib,json,lzma,math,sys,zipfile
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from stage import PHASE
import make_plan
from bootstrap_control import total
from recover import codes
sys.path.insert(0,str(HERE/'helpers'))
from check_result import check
from s1_check import verify as s1_check
# s1_probe.py の ARM_FLAGS（Kaggle側の外部traceが記録する腕の定数の名前）をHostでもそのまま読む（codec をHostで読み込まない）
ARM_FLAGS=next(ast.literal_eval(n.value) for n in ast.parse((HERE/'helpers/s1_probe.py').read_text()).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id',None)=='ARM_FLAGS')
MIB=1024**2
BASE,CAND='LC','SPR'
HUNTERS=('HS3','HK2')
SLOW=('B26','A25')
OPPONENTS=HUNTERS+('BMR',)+SLOW
MIN_ROWS_FIRST_JOB=dict(E2=20.0,EVF=1.0,PD=5.0,RC=10.0)   # lc-design judge.MIN_ROWS_PER_MATCH と同じ（SPR でも4因子が当たっていること）
sys.path.insert(0,str(ROOT/'experiments/2026-12-13_spr-design'))
import judge as spr_judge   # SPR の仕組みの確認の閾値（design.md 3章）
FACTOR_COUNTER=dict(E2='e2_applied',EVF='evf_early_applied',PD='pd_applied',RC='rc_applied')
EVF_FLOAT_LIMITS={'evf_max_dev':(1e-14,1e-12),'evf_max_deploy_dev':(1e-14,1e-9),'evf_max_turn_change_deg':(1e-9,180.0+1e-9)}   # (Hostとの差, 上限)。EVF探索の verify.py と同じ


def same_probe_report(host,saved):
    """Hostの再計算とKaggle側の s1_check.json の一致（G2探索・V3の verify.py と同じ許容：三角関数の丸めのmacOS/Linux差）"""
    assert host.keys()==saved.keys()
    for key in host:
        if key in ('max_body_conversion_error','max_actual_last_action_error'):
            gap=2e-12+1e-14 if key=='max_body_conversion_error' else 1e-14
            assert math.isfinite(host[key]) and math.isfinite(saved[key]) and abs(host[key]-saved[key])<=gap
            limit=2e-11 if key=='max_body_conversion_error' else 5e-7
            assert 0<=host[key]<limit and 0<=saved[key]<limit
        elif key in EVF_FLOAT_LIMITS:
            gap,limit=EVF_FLOAT_LIMITS[key]
            assert math.isfinite(host[key]) and math.isfinite(saved[key]) and abs(host[key]-saved[key])<=gap and 0<=host[key]<=limit and 0<=saved[key]<=limit,key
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
    over=read(HERE/'spr_opponents.json')['overrides']['BMR']
    with zipfile.ZipFile(ROOT/'zip_data/simulator_dist_v1.2.0.zip') as z:config=z.read('Agents/BenchMark/config.json');args=z.read('Agents/BenchMark/args.json')
    assert set(over)=={'args.json'}
    args=base64.b64decode(over['args.json']['b64'])
    return json.loads(config)[json.loads(args)['type']]


def opponent_pins(card,fixed):
    o=card['opponent']
    if o in SLOW:return fixed['SPR']['base']['spec']['bindings']['opponents'][o]['members_sha256']
    if o in HUNTERS:return fixed['SPR']['opponents'][o]['members_sha256']
    if o=='BMR':return read(HERE/'spr_opponents.json')['members_sha256']['BMR']
    assert o==BASE and card['block']=='H' and card['variant']==CAND
    return fixed['SPR']['arms'][o]['members_sha256']


def rule_checks(variant,p):
    """腕ごとの規則の全行再計算の集計：どの規則も全行で評価され、評価の例外は0。LC・LCD とも土台は L2（D2・W1・W2・Q1・切り替え630秒の守り役）に
    E2・PD・RC の記録が全行にあり（評価の例外・合法入力の欠けは0、PD・RC は全行で NN の入力を読んだ）、control の行を evf_verify が全行再計算した集計を持つ。
    どちらの腕も e1・q2・s3・t1・ev1 の集計は無い。LC には hg・g2 の集計も無い。
    LCD は hg の記録が全行にあり（hg_verify が評価の例外を違反にする）、働いている行にだけ g2（守り役の高度保持）の記録がある（LCH 探索の verify.py と同じ）。
    さらに LCD は hr・hr_hold の記録が全行にあり（lcd_verify の HR の段が全行で評価し、評価の例外は0）、gate でない行の hr_hold は 'not gated'。"""
    r=p['rules'];n=p['records'];assert r is not None and r['rows']==n and n>0
    assert r['p1_records']==n and r['invalid']==0  # D2の担当
    assert r['w1_records']==n and r['w1_invalid']==0 and r['n1_records']==0
    assert r['w2_records']==n and r['w2_invalid']==0 and r['q1_records']==n and r['q1_invalid']==0
    assert r['l1_records']==n and r['l1_invalid']==0 and r['l2_applied_before_switch']==0  # 守り役（切り替え630秒。HG の早い行は hg_verify が戻してから渡す）
    other=('e1_','q2_','s3_','t1_','ev1_');assert not any(k.startswith(other) for k in r),sorted(k for k in r if k.startswith(other))
    evf={k for k in r if k.startswith('evf_')}
    assert r['e2_records']==n and r['e2_invalid']==0
    assert r['pd_records']==n and r['pd_invalid']==0 and r['pd_no_snapshot']==0 and r['pd_nn_rows']==n
    assert r['rc_records']==n and r['rc_invalid']==0 and r['rc_no_snapshot']==0 and r['rc_not_used']==0 and r['rc_nn_rows']==n
    assert r['rc_launch_rows']<=r['rc_applied'] and r['rc_blocked_without_launch']==r['rc_blocked_rows']
    assert {'evf_rows','evf_deploy_tick','evf_update','evf_early_first','evf_early_cont','evf_degenerate','evf_applied','evf_early_applied','evf_ev1_changed_early','evf_reached','evf_corrected','evf_consecutive_checked','evf_fighters'}==evf,sorted(evf)
    assert r['evf_rows']==r['evf_deploy_tick']+r['evf_update']+r['evf_early_first']+r['evf_early_cont'] and r['evf_applied']==r['evf_reached']+r['evf_corrected']
    assert r['evf_applied']+r['evf_degenerate']==r['evf_update']+r['evf_early_first']+r['evf_early_cont'] and r['evf_early_applied']<=r['evf_early_first']+r['evf_early_cont']
    assert r['evf_ev1_changed_early']==0
    if variant==CAND:
        assert r['hg_records']==n and r['g2_records']==r['hg_active_rows'] and r['g2_invalid']==0 and r['g2_other']==0
        assert r['hg_before_switch_active_rows']<=r['hg_active_rows'] and r['hg_fighters']>=1 and isinstance(r['hg_triggered'],bool)
        assert r['g2_applied']<=r['g2_records'] and len(r['hold_altitudes_after_trigger_180'])<=r['g2_applied'] and r['hg_triggered']==(r['hg_active_rows']>0)
        assert r['hr_records']==n and r['hr_gate_invalid']==0 and r['hr_hold_invalid']==0 and r['hr_hold_other']==0
        assert r['hr_gated_rows']<=r['hg_active_rows'] and r['hr_high_limit_rows']<=r['hr_gated_rows'] and r['hr_target_restored']<=r['hr_high_limit_rows']
        assert r['hr_restored_launch_rows']<=r['hr_target_restored'] and r['hr_escort_boundary']<=r['hr_high_limit_rows']
        assert r['hr_hold_applied']+r['hr_hold_delayed']+r['hr_hold_not_gated']+r['hr_hold_not_striker']+r['hr_hold_not_intervening']+r['hr_hold_no_roles']+r['hr_hold_other']==n
        assert r['hr_hold_not_gated']==n-r['hr_gated_rows'] and r['hr_hold_changed']<=r['hr_hold_applied'] and r['hr_hold_boundary']<=r['hr_hold_applied']
        assert len(r['hr_hold_altitudes_after_trigger_240'])<=len(r['hr_hold_altitudes_after_trigger_180'])<=r['hr_hold_applied'] and type(r['hr_hold_delayed']) is int and r['hr_hold_delayed']<=r['hr_gated_rows']
        # SPR：spr_verify が全行で記録を再計算した集計（働いた行＋変えない行＝全行、phase の行数の和＝全行）
        assert r['spr_rows']==n and r.get('spr_sprint',0)+r.get('spr_kept',0)==n and r.get('spr_applied',0)<=r.get('spr_sprint',0)
        assert sum(v for k,v in r.items() if k.startswith('spr_phase_'))==n and r.get('spr_race_sprint',0)<=r.get('spr_sprint',0)
        assert r.get('spr_turn_changed',0)<=r.get('spr_applied',0)<=r.get('spr_turn_changed',0)+r.get('spr_pitch_changed',0)
        assert r['spr_altitude_rows_after120']<=r.get('spr_sprint',0) and (r['spr_altitude_median_after120_m'] is None)==(r['spr_altitude_rows_after120']==0)
    else:
        assert variant==BASE and not any(k.startswith(('hg_','g2_','hr_','spr_')) for k in r) and 'hg_triggered' not in r
    return True


def mechanism_values(g_rules):
    """GブロックのSPRの試合の [(相手, rules)] から、judge.mechanism_check へ渡す4つの値（spr-design design.md 3章）。
    (a) SPR の働く行が1行以上ある試合の割合、(b) SPR が行動を変えた行の1試合平均、(c) 試合ごとの120秒以降の働く行の高度の中央値の、試合の間の中央値（無ければ None）、
    (d) 速攻型の試合のうち、HR の gate の後に SPR が働いた行がある試合の割合。"""
    for o,r in g_rules:
        assert o in OPPONENTS and type(r['spr_rows']) is int and r['spr_rows']>0,(o,r.get('spr_rows'))
        for k in ('spr_sprint','spr_applied','spr_race_sprint'):assert type(r.get(k,0)) is int and r.get(k,0)>=0,(o,k)
        m=r['spr_altitude_median_after120_m'];assert m is None or (type(m) in (int,float) and math.isfinite(m)),(o,m)
        # LCD の HR の集計（SPR を戻した行）も型を確かめる（LCD 探索の mechanism_values と同じ）
        assert type(r['hr_hold_applied']) is int and r['hr_hold_applied']>=0 and type(r['hr_hold_delayed']) is int and r['hr_hold_delayed']>=0,(o,r.get('hr_hold_applied'))
        xs=r['hr_hold_altitudes_after_trigger_240'];assert isinstance(xs,list) and all(type(a) in (int,float) and math.isfinite(a) for a in xs) and (r['hr_hold_applied']>0 or not xs)
    hunters=[r for o,r in g_rules if o in HUNTERS]
    if not hunters:raise ValueError('no hunter matches')
    meds=sorted(float(r['spr_altitude_median_after120_m']) for o,r in g_rules if r['spr_altitude_median_after120_m'] is not None)
    median=None
    if meds:
        k=len(meds)//2;median=meds[k] if len(meds)%2 else (meds[k-1]+meds[k])/2.0
    return dict(sprint_match_rate=sum(r.get('spr_sprint',0)>0 for o,r in g_rules)/len(g_rules),
                sprint_applied_per_match=sum(r.get('spr_applied',0) for o,r in g_rules)/len(g_rules),sprint_altitude_median_m=median,
                hunter_race_rate=sum(r.get('spr_race_sprint',0)>0 for r in hunters)/len(hunters))


def verify_case(dest,card,fixed):
    d=Path(dest);assert read(d/'card.json')==card and card['variant']==CAND
    assert read(d/'initial_config.json')['manager']['seed']==card['seed']
    c=check(d,card);assert c==read(d/'check.json')
    actual=read(HERE/'actual_zip.json')
    # 相手：自己対戦は展開した提出用ZIPの複製（全memberのSHA）、ほかは R0〜G2H の実ZIP7と同じ projection の相手
    ob=read(d/'opponent_binding.json');assert ob['opponent']==card['opponent']
    if card['opponent']=='self':assert ob==dict(opponent='self',members_sha256=actual['members_sha256'])
    else:assert card['opponent'] in ('H4','BenchMark','C0') and set(ob)=={'opponent','module'} and isinstance(ob['module'],str)
    # 規則の全行再計算：Hostで s1_check を独立に実行し、Kaggle側の s1_check.json と一致する
    p=s1_check(d);same_probe_report(p,read(d/'s1_check.json'));rule_checks(CAND,p)
    # こちら側（自己対戦は両陣営）：記録の外部traceの、Agent本体のSHA・S1の有無・腕の定数が、凍結した腕と一致する
    arm=fixed['SPR']['arms'][CAND];manifest=read(d/'s1_probe_manifest.json')
    assert manifest['status']=='closed' and manifest['Agent_Source_bytes_changed'] is False and manifest['extra_NN_calls']==0 and manifest['records']>0
    assert manifest['RNG_checks']==manifest['records'] and len(manifest['modules'])==(2 if card['opponent']=='self' else 1)
    for v in manifest['modules'].values():
        assert v['Agent_source_SHA256']==arm['members_sha256']['R8ContestPyAgentSample01.py']==actual['members_sha256']['R8ContestPyAgentSample01.py']
        assert v['S1'] is True and v['strikers']==arm['strikers']==1 and v['arm_flags']=={k:arm['flags'].get(k) for k in ARM_FLAGS} and v['EVF_control_hook'] is True
    assert (manifest['control_rows']>0)==(p['rules']['evf_rows']>0)
    stream=read(d/'stream_manifest.json');h=hashlib.sha256();size=0;count=0;header=None;cold=0
    with lzma.open(d/'calls.jsonl.xz','rb') as f:
        for line in f:
            h.update(line);size+=len(line);count+=1;row=json.loads(line)
            if row['kind']=='header':header=row
            if row['kind']=='step':
                cold+=row['cold']
                if row['neural']:assert row['mask']['restored']
    assert header and cold==sum(x['neural'] for x in header['factories'])
    neural={x['module'] for x in header['factories'] if x['neural']};assert 'SubmissionAgent' in neural
    if card['opponent']=='self':assert neural=={'SubmissionAgent','OpponentAgent'}
    assert stream['completed'] and stream['uncompressed_sha256']==h.hexdigest() and stream['uncompressed_bytes']==size and stream['rows']==count
    replay=read(d/'replay.json');assert replay['status']=='passed' and replay['input_sha256']==sha(d/'calls.jsonl.xz') and replay['exact_policy_actions_NN_hidden_RNG']
    assert len(replay['proofs'])==2 and replay['proofs'][0]['output_sha256']==replay['proofs'][1]['output_sha256']
    assert total(d)<=4*MIB
    return c,p,total(d),read(d/'timing.json')['all_case_seconds']


def job_structure(job):
    """jobのカードが、make_planの7条件（H4赤/青、BenchMark赤/青、C0赤/青、自己対戦赤）を予約seedで並べたもの（先頭1戦＋残り6戦）に一致する"""
    cards=make_plan.cards(read(HERE/'spr_seed_binding.json')['reserved_ranges']['actual_zip7'])
    want={'actual_ZIP_0':cards[:1],'actual_ZIP_1':cards[1:]}[job['id']]
    assert job['phase']==PHASE=='actual_ZIP' and job['cards']==want
    assert all(c['variant']==CAND and c['mode']=='normal' and c['phase']=='actual_ZIP' for c in job['cards'])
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
    assert read(out/'summary.json')['status']=='complete_pending_api_recovery' and read(out/'fixed_SPR_Source_binding.json')==fixed
    assert read(out/'spr_opponents.json')==read(HERE/'spr_opponents.json')
    environment=read(out/'environment.json');base=fixed['SPR']['base']
    assert environment['distribution_version']=='1.2.0' and {n:v['sha256'] for n,v in environment['installed_wheels'].items()}==base['spec']['distribution']['wheels']
    # 腕の組み立て：全memberのSHAが凍結どおり、提出ZIPの LC は提出ZIPと同じbytesに作り直せた
    b=read(out/'arm_bindings.json');assert b['status']=='arms_and_opponents_assembled_and_bound' and b['zip_copied_to_output'] is False and set(b['arms'])=={BASE,CAND}
    for arm,x in b['arms'].items():
        a=fixed['SPR']['arms'][arm];assert x['members_sha256']==a['members_sha256'] and x['submitted']==a['submitted'] and x['zip_sha256']==a['zip_sha256']
        if a['submitted']:assert x['rebuilt_equals_submitted_zip'] is True and x['rebuilt_zip_sha256']==a['zip_sha256']
    assert fixed['SPR']['arms'][BASE]['submitted'] is True and fixed['SPR']['arms'][CAND]['submitted'] is False
    checks=[];probes=[];sizes=[];times=[]
    for card in job['cards']:
        c,p,size,seconds=verify_case(out/'matches'/card['card_id'],card,fixed)
        checks.append(c);probes.append(p);sizes.append(size);times.append(seconds)
    job_structure(job)
    # Kaggle側で再現した提出用ZIPのSHA・bytes・全memberがHostのZIPと一致し、その展開物だけを自軍Agentにしたこと
    actual=read(HERE/'actual_zip.json');assert sha(HERE/actual['name'])==actual['zip_sha256'] and (HERE/actual['name']).stat().st_size==actual['bytes']
    assert actual['members_sha256']==fixed['SPR']['arms'][CAND]['members_sha256']
    assert read(out/'actual_ZIP_binding.json')==dict(status='SubmissionAgent_extracted_from_actual_ZIP_bytes',zip_sha256=actual['zip_sha256'],bytes=actual['bytes'],members_sha256=actual['members_sha256'],zip_copied_to_output=False)
    assert total(attempt)<=job['all_raw_cap_bytes']
    return dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],
        inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inventory),raw_bytes=sum(p['bytes'] for p in inventory.values()),output_root=str(out),checks=checks,
        probes=probes,verified_matches=len(job['cards']),case_bytes=sizes,case_seconds=times,notebook_wall_seconds=read(out/'job_timing.json')['notebook_wall_seconds'],
        actual_zip_sha256=actual['zip_sha256'],actual_zip_bytes=actual['bytes'],SubmissionAgent_from_actual_ZIP_bytes=True,performance_samples_added=0)
