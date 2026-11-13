"""native全回収後だけ集計とレビューZIPを作成。保存rawの削除/再実行はしない。"""
from collections import Counter,defaultdict
from datetime import datetime,timezone
import hashlib,json,lzma,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp
from bootstrap_control import total


def rows(p):
    with lzma.open(p,'rt') as f:
        for line in f:yield json.loads(line)


def main():
    assert not (HERE/'completion.json').exists()
    done=read(HERE/'native_completion.json');assert done['status']=='D1_source_native8_all_recovered_independently_verified'
    cases=[];shots=[];all_files={};source=read(HERE/'source_manifest.json')
    for jid,report in done['reports'].items():
        if jid=='source':continue
        out=Path(report['output_root']);job=read(out/'job.json')
        for card in job['cards']:
            d=out/'matches'/card['card_id'];check=read(d/'probe_check.json')
            for p in d.rglob('*'):
                if p.is_file():all_files[str(p.relative_to(ROOT))]=dict(bytes=p.stat().st_size,sha256=sha(p))
            if card['mode']=='normal':continue
            legal=list(rows(d/'legal_agent.jsonl.xz'));deploy=[r for r in legal if r['kind']=='deploy']
            group={};commands=defaultdict(list)
            for team in ('Red','Blue'):
                ds=[r for r in deploy if r['fighter'].startswith(team+'/')];c=Counter()
                for r in ds:
                    reason=('no_target' if not r['action']['target'] else 'empty_ammo' if r['launchable'] is False and not r['remaining_ammo'] else 'not_launchable_armed' if r['launchable'] is False else 'simultaneous_limit' if r['simultaneous_ok'] is False else 'range' if r['range_ok'] is False else 'cooldown' if r['cooldown_ok'] is False else 'command')
                    c[reason]+=1
                    if r['filtered_target']>0:commands[r['fighter']].append(r)
                group[team]=dict(c)
            config=read(d/'initial_config.json')['factory'];prev={};delay={}
            for team in ('Red','Blue'):
                prev[f'{team}/{team}E']=0
                for i in range(1,5):
                    a=config['PhysicalAsset'][f'{team}Fighter{i}']['config'];name=f'{team}/{team}F{i}'
                    prev[name]=a['weapon']['numMsls'];delay[name]=config['Controller'][a['pilot']['model']]['config']['delay']
            external=list(rows(d/'external_events.jsonl.xz'));matched=0;unassigned=0
            for e in external:
                changes=[x['name'] for x in e['fighters'] if prev[x['name']]-x['remaining']==1]
                prev={x['name']:x['remaining'] for x in e['fighters']}
                if e['kind']!='Shot':continue
                assert len(changes)==1,('Shot owner ambiguous',changes)
                owner=changes[0];candidates=[r for r in commands[owner] if abs(e['time']-r['time']-delay[owner])<1e-6]
                matched+=len(candidates)==1;unassigned+=len(candidates)!=1
                shots.append(dict(card_id=card['card_id'],time=e['time'],fighter=owner,configured_delay=delay[owner],unique_prior_command=len(candidates)==1,
                    candidate_commands=[dict(time=r['time'],observed_target_uuid=r['observed_target_uuid']) for r in candidates],source='external event and ammo snapshot, never Agent input'))
            cases.append(dict(card=card,probe=check,gates_by_team=group,Shot_owner_unique=True,Shot_command_delay_matched=matched,Shot_command_delay_unassigned=unassigned,
                Hit_events=[{k:v for k,v in e.items() if k not in ('fighters','raw')} for e in external if e['kind']=='Hit']))
    assert len(cases)==4
    save(HERE/'diagnosis.json',dict(status='native8_diagnostic_complete',measured_cases=cases,actual_Shot_events=shots,
        all_Shotevent_owners_unique=True,score_improvement_claimed=False,new_GPU_seconds=0,legal_external_streams_separate=True))
    save(HERE/'raw_file_pins.json',all_files)
    view=sum(c['probe']['escort_views'] for c in cases);missing=sum(c['probe']['escort_MWS_key_missing'] for c in cases);positive=sum(c['probe']['escort_MWS_positive'] for c in cases)
    result=f'''# D1 native検証結果\n\nSource固定・新4seedの全監査→先頭通常/計測2戦→資源再予測→残6戦を全回収・独立検査した。新GPU/学習/競技投稿0、R0維持。\n\n護衛の共有観測は{view}件、そのうちMWSキー欠測{missing}件、正の警報{positive}件。元D0の配布C++のradar分岐と照合する。キー欠測と警報0を同じ意味にしない。護衛自身の内部センサを迂回取得してAgentへ戻していない。\n\n射撃ゲートは`diagnosis.json`の各相手/色/チーム別に、標的なし/残弾0/残弾ありlaunchable不可/同時発射制限/射程/cooldown/通過指令を集計した。外部Shotは全件、弾数減少から発射元が一意。実Shotと先行指令の個別対応・Hitの目標は同ファイルへ記録した。遅延一致が一意にならない事例を成功へ変換していない。\n\n元deployと計測版は可逆AST一致、射撃384条件で状態更新・短絡評価・Accessor順序/回数一致。各native実行の全保存入力/両チーム/NN/hidden/Python・numpy・torch RNGを通常/計測で厳密再生。Agent計測のRNG不変も検査した。別process間のIRST UUID順序変動があるため、別native実行同士の終局点差を中立性や性能差の根拠にしていない。\n\n全原票はruns配下を保持し、raw_file_pins.jsonから参照。失敗/未応答時の旧版も保持する。レビューZIPには計測Source・コード・全検査票・診断・同一R0を収録。元rawの再監査には保持された回収先が必要。\n\n次はこの計測結果に基づき、届く合法観測を用いる任務切替と、元NNが射撃を選んだ場合の標的選択を一つずつ設計する。今回の診断8戦を性能改善の標本へ足さない。元GPU22h/絶対期限・重みは維持する。\n'''
    (HERE/'result.md').write_text(result)
    archive=HERE/'artifacts/d1_native_probe_20261113_review.zip';archive.parent.mkdir(exist_ok=True)
    inputs=[p for p in HERE.iterdir() if p.is_file() and p.suffix in ('.py','.json','.md','.gz','.zip') and p.name not in ('terminal_cache.json','api_rate.json')]+list((HERE/'helpers').glob('*.py'))
    manifest={};ready=ROOT/'submissions/learnerr0_v120_20261112_ready.zip';assert sha(ready)=='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for p in inputs:
            name='diagnostic/'+str(p.relative_to(HERE));z.write(p,name);manifest[name]=sha(p)
        z.write(ready,'selected_R0/'+ready.name);manifest['selected_R0/'+ready.name]=sha(ready)
        z.writestr('member_SHA.json',json.dumps(manifest,indent=2))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for n,h in manifest.items():assert hashlib.sha256(z.read(n)).hexdigest()==h
    assert total(HERE)<512*1024**2
    save(HERE/'artifact_manifest.json',dict(path=str(archive.relative_to(ROOT)),bytes=archive.stat().st_size,sha256=sha(archive),CRC_and_all_member_SHA_verified=True))
    save(HERE/'completion.json',dict(status='D1_native8_all_recovered_verified_and_exported',at=stamp(),new_matches=8,new_GPU_seconds=0,Source=done['reports']['source']['kernel_ref'],reports_sha256=sha(HERE/'native_completion.json'),diagnosis_sha256=sha(HERE/'diagnosis.json'),artifact_manifest_sha256=sha(HERE/'artifact_manifest.json'),retained_bytes=total(HERE),first_gate_sha256=sha(HERE/'first_pair_gate.json'),score_improvement_claimed=False,selected='R0'))
    print(json.dumps(read(HERE/'completion.json')))


if __name__=='__main__':main()
