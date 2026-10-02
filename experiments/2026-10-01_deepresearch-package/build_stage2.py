"""C01観察後のDeep Research添付を8ファイルへまとめる。保存ログの読取りだけ。"""
import ast
import csv
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=ROOT/'results/deepresearch_20261001'
OUT=ROOT/'results/deepresearch_stage2_20261001'
CASES=('C01','C02','C03','C04')


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def csvrows(p):
    with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def csvwrite(p,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with Path(p).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
def jwrite(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def original_file_note(name):return f'\n\n===== 元資料: {name} / SHA256 {sha(BASE/name)} =====\n'
def excerpt(source,start,end):
    lines=(BASE/source).read_text().splitlines()
    return original_file_note(source)+f'元ファイル行{start}〜{end}\n'+ '\n'.join(f'{i}: {lines[i-1]}' for i in range(start,min(end,len(lines))+1))+'\n'


def main():
    attach=OUT/'attach_now';attach.mkdir(parents=True,exist_ok=True)
    optional=OUT/'optional_images';optional.mkdir(exist_ok=True)
    # 過去パッケージの整合性を先に確認。今回は書き換えない。
    original=read(BASE/'manifest.json');entries={r['path']:r for r in original['files']}
    required=['upload_first/RESEARCH_BRIEF.txt','05_DATA_DICTIONARY.txt','context/formal_160_statistics.json',
        'data/selected_16_diagnostics.json','context/actual_match_rulers.json','context/actual_evaluated_agent_config.json',
        'context/model_config.json','context/args.json','context/R8ContestPyAgentSample01.py',
        'context/R8ContestTorchNNSampleForHandyRL.py','context/evaluated_fight.py',
        'context/MissileRangeUtility_source_reference.cpp','context/previous_shot_threshold_result.md',
        'context/previous_guard_result.md','context/previous_evasion_confirmation.md','context/previous_h4_overnight.md']
    for name in required:assert sha(BASE/name)==entries[name]['sha256'],name
    context='''Deep Researchの追加資料：C01〜C04の8試合（4対）\n\n前段のC01観察回答を同じ会話で引き継ぐ。C02/C03/C04は観察回答で提案された比較条件。8試合は診断用であり、全160戦の正式統計と区別する。\n\n重要な訂正・区別：\n・events.csvのobserved_time_sは、ミサイルがシミュレータ真値traceに初登場した記録時刻。Agentの捕捉/検知時刻ではない。「633秒にAgentが敵弾を検知した」と解釈しない。実際のAgent観測はdecisions.csvのobserved_tracks/MWS、controls.csvの判断直前MWSで確認する。\n・敵F2/F4が追いかける意図、どの弾が機体喪失を起こしたか、未選択の全標的の射撃可能性は、これらの資料だけで確定しない。\n・frameのstateはstep後、action_timeは直前の判断時刻。controlsはaction_timeとdecision_timeを一致させ、state記録時刻を別列へ出す。原票の未評価ゲートは空欄を保持する。\n・新しい対戦/学習/Agent変更を今回行っていない。Deep Researchは研究と計画まで。\n\n添付対応：\n01=背景/列定義/正式統計、02=8試合summaryと元SHA、03=イベント、04=観測と射撃判断、05=全機/ミサイル軌跡、06=保存された方位/高度等の指令と判断直前MWS、07=実行設定/コード抜粋、08=過去の比較結果。CSVはcase/candidate/seed/color/opponentで結合する。\n\n03〜05は元CSVの各行へ識別5列を追加して結合しただけで、数値丸めや補完は行っていない。06のみ、検査済みtraceのstate.decisionsから今回追加抽出した方位/高度/Throttle指令。実舵角/実機姿勢/旋回率そのものではない。大きいCSVはデータ解析機能で読み込み、行数/キー/区間集計を確認してから結論を出す。読めなければ、そのファイル名とできなかった処理を明記し、残る根拠だけで調査する。\n\nCSVの時刻単位はシミュレーション秒。frame時刻とAgent観測航跡の時刻も区別。missileの標的は初出/current標的で命中先と同義ではない。\n'''
    for name in ('upload_first/RESEARCH_BRIEF.txt','05_DATA_DICTIONARY.txt'):
        context+=original_file_note(name)+(BASE/name).read_text()
    context+=original_file_note('context/formal_160_statistics.json')+(BASE/'context/formal_160_statistics.json').read_text()
    context+='''\n\n追加列の定義：\n06のdecision_time_sは判断直前の状態時刻、recorded_state_time_sは制御出力が保存されたstep後の状態時刻。horizontal/verticalは型名と値を別列へ保存。Az_BODYは相対方位、Az_NEDはNED方位、Elは仰角でいずれもrad。Altならm。Throttleの値の意味はthrottle_typeで確認。command_missing=Trueは値がなかった場合で、制御ゼロに補わない。\nmws_tracks_before_actionは当該機体の判断直前MWSトラック。方向・座標系等はJSONの元表現を保持し、完全な機体姿勢へ変換しない。post-stepのMWSと判断直前MWSは混同しない。\n'''
    (attach/'01_CONTEXT_AND_DICTIONARY.txt').write_text(context)
    summaries=[];merged={k:[] for k in ('events','decisions','trajectories')};controls=[];sources=[]
    for case in CASES:
        for candidate in ('L50','B42'):
            folder=BASE/'data'/f'{case}_{candidate}'
            summary=read(folder/'summary.json');summaries.append(summary)
            ids={k:summary[k] for k in ('case','candidate','seed','color','opponent')}
            for kind in merged:
                p=folder/f'{kind}.csv';rel=str(p.relative_to(BASE));assert sha(p)==entries[rel]['sha256']
                rows=csvrows(p);merged[kind].extend(dict(**ids,**r) for r in rows)
                sources.append(dict(file=rel,sha256=sha(p),rows=len(rows)))
            raw=ROOT/summary['source_directory']/'trace.jsonl.gz'
            assert sha(raw)==summary['source_files_sha256']['trace.jsonl.gz']
            decisions={(float(r['time_s']),r['asset']):r for r in csvrows(folder/'decisions.csv')}
            previous=None
            with gzip.open(raw,'rt') as f:
                for line in f:
                    frame=json.loads(line);state=frame['state']
                    if previous is not None:
                        t=frame['action_time'];assert t==previous['time']
                        own=summary['color']
                        commands={name:command for agent,group in state['decisions'].items()
                                  if agent.startswith(own+'_') for name,command in group.items()}
                        for name,a in previous['fighters'].items():
                            if not name.startswith(own+'/'+own+'F') or not a['alive']:continue
                            decision=decisions[(float(t),name)];cmd=commands.get(name,{})
                            firing=cmd.get('Fire');mws=(a.get('mws') or {}).get('track',[])
                            assert int(decision['mws_count'])==len(mws)
                            if firing is not None:assert firing[0]==(decision['fire_accepted']=='True')
                            values={}
                            for key in ('Horizontal','Vertical','Throttle'):
                                v=cmd.get(key)
                                values[key.lower()+'_type']=v[0] if v else ''
                                values[key.lower()+'_value']=v[1] if v and len(v)>1 else ''
                            controls.append(dict(**ids,decision_time_s=t,recorded_state_time_s=state['time'],asset=name,
                                command_missing=not bool(cmd),**values,
                                fire_command=firing[0] if firing else '',
                                fire_target=(firing[1].get('truth') if firing and firing[0] else ''),
                                roll=json.dumps(cmd.get('Roll'),ensure_ascii=False),
                                mws_count_before_action=len(mws),mws_tracks_before_action=json.dumps(mws,ensure_ascii=False)))
                    previous=state
            assert len([r for r in controls if r['case']==case and r['candidate']==candidate])==len(decisions)
            launches=[r for r in merged['events'] if r['case']==case and r['candidate']==candidate
                      and r['kind']=='missile_launch' and r['asset'].startswith(summary['color']+'/')]
            assert len(launches)==summary['actual_launches']
    for case in CASES:
        pair=[s for s in summaries if s['case']==case];assert pair[0]['initial_state_sha256']==pair[1]['initial_state_sha256']
    jwrite(attach/'02_MATCH_SUMMARIES.json',summaries)
    for number,kind in ((3,'events'),(4,'decisions'),(5,'trajectories')):
        csvwrite(attach/f'{number:02}_C01_C04_{kind.upper()}.csv',merged[kind])
    csvwrite(attach/'06_C01_C04_CONTROLS.csv',controls)
    code='実際の評価設定とコード。出所は元パッケージのSHA照合済み。L50/B42は同じ実行Agentで重みが異なる。\n'
    for name in ('context/actual_match_rulers.json','context/actual_evaluated_agent_config.json','context/model_config.json','context/args.json'):
        code+=original_file_note(name)+(BASE/name).read_text()
    source='context/R8ContestPyAgentSample01.py';tree=ast.parse((BASE/source).read_text())
    for node in ast.walk(tree):
        if isinstance(node,ast.FunctionDef) and node.name in ('deploy','control'):
            code+=excerpt(source,node.lineno,node.end_lineno)
    code+=excerpt('context/evaluated_fight.py',420,532)
    code+=excerpt('context/MissileRangeUtility_source_reference.cpp',1,72)
    code+='\nこのC++はローカル配布ソースの参照で、実行wheelの機械語との同一性は今回検証していない。\n'
    code+=excerpt('context/R8ContestTorchNNSampleForHandyRL.py',28,153)
    (attach/'07_CODE_AND_CONFIG.txt').write_text(code)
    past='過去の失敗案。最新の回収記録を優先。旧案の未実行履歴や原リポジトリの相対参照は今回の状態と混同しない。\n'
    for name in ('context/previous_shot_threshold_result.md','context/previous_evasion_confirmation.md','context/previous_guard_result.md'):
        content=(BASE/name).read_text().split('\n---\n')[0]
        past+=original_file_note(name)+content
    name='context/previous_h4_overnight.md';content=(BASE/name).read_text();start=content.index('## 2026-09-17回収')
    past+=original_file_note(name)+content[start:]
    (attach/'08_PAST_EXPERIMENTS.txt').write_text(past)
    for case in ('C02','C03','C04'):
        name=f'images/{case}_contact_sheet.png';assert sha(BASE/name)==entries[name]['sha256']
        shutil.copy2(BASE/name,optional/f'{case}_contact_sheet.png')
    prefix='''前のC01観察回答を引き継いで、以下の調査を行ってください。今回の添付は8ファイルで、C01/C02/C03/C04の計8試合（4対）の原票、実制御、設定/コード、過去の比較、正式160戦統計です。元の全16試合の原票を読めたとは言わないでください。C05〜C08は必要な場合に追加を指定してください。\n\nCSVはデータ解析機能で読み、ファイルごとの行数とcase/candidate一覧を冒頭に記載。未評価ゲートの空欄は不明のまま保持。イベントのobserved_time_sは真値ログへの初出時刻で、Agentの検知時刻ではありません。\n\n前の回答で挙がった不足を原票で埋め、C01の全実発射対象/時刻、F2/F3の無発射区間の観測・選択・ゲート、F4とBlueF2/F4の相対運動とミサイル標的/MWS/実旋回モード、C02〜C04の支持例・反例を先に確認してください。Fire指令と実発射は時刻・target・弾数を照合し、対応が一意でない場合は不明にしてください。命中原因や敵の追跡意図は推測で補わないでください。重要時刻のPNGがなくても、同じ時刻の軌跡/判断/制御CSVを使えます。\n\n添付名の対応は01_CONTEXT_AND_DICTIONARY.txtにあります。actual_match_rulersやAgent/evaluated_fight.pyは07_CODE_AND_CONFIG.txt、正式統計は01、試合summaryは02、過去結果は08に収録されています。これらの元ファイルが個別添付されていないことを欠損と扱わず、収録箇所を参照してください。\n\n'''
    prefix=prefix.replace('実制御','保存された方位等の指令').replace('実旋回モード','方位指令モード')
    (OUT/'SEND_THIS_PROMPT.txt').write_text(prefix+(BASE/'prompts/03_DEEP_RESEARCH.txt').read_text())
    readme='''添付するファイルは attach_now/ の8ファイルです。フォルダ自体やZIPではなく、展開して中のファイルを添付してください。\n\n1. 前の観察回答と同じWork会話を続ける。\n2. attach_now/ の01〜08を添付。すでに送ったC01画像2枚やRESEARCH_BRIEF/EVIDENCE_REPORT/case_indexは同じ会話なら再添付不要。\n3. Deep Researchを選び、SEND_THIS_PROMPT.txtの本文をコピーして送信。元の03_DEEP_RESEARCH.txtの内容に、今回のファイル名・時刻の注意を追記済みなので、両方を重ねて送らない。\n4. 添付数制限に当たる場合は01〜04と05〜08を別々のメッセージで送る。最初の送信には「残りを添付するので調査開始を待ってください」と付記し、全部送ってから調査プロンプトを送る。\n5. 新しい会話を使う場合は、前の観察回答の全文を貼り付け、元のC01画像2枚も追加する。\n\noptional_images/のC02/C03/C04一覧3枚は追加比較を図でも確認したい場合だけ添付。小文字の精読が必要なら元ZIPのimages/C02_t....png等を指定。MP4/HTML/全ZIPを最初に再添付する必要はありません。\n\n今回のCSVは原票をまとめたもので、真値と観測・制御時刻を区別します。06だけは元traceから今回追加抽出した実制御出力です。前段で求められた全標的の反実仮想射撃可能性/命中原因/完全姿勢は追加されていません。\n\n次の設定は既存ガイドに従いWork / GPT-6.1 Sol、調査で選択できる場合effort High。設定欄がない場合はDeep Researchの既定設定。1回の調査に絞り、追加は不足した論点だけ。今回こちらでDeep Researchを開始したものではありません。\n'''
    readme=readme.replace('実制御出力','保存された方位/高度/Throttle指令（実姿勢や実舵角ではない）')
    (OUT/'HOW_TO_ATTACH.txt').write_text(readme)
    files=[p for p in OUT.rglob('*') if p.is_file() and p.name!='manifest.json']
    assert len(list(attach.iterdir()))==8
    for p in files:
        assert p.suffix not in ('.pth','.pt','.whl','.zip') and not p.name.startswith('.env')
    manifest=dict(selected_cases=list(CASES),selected_matches=8,source_package_manifest_sha256=sha(BASE/'manifest.json'),
        source_csvs=sources,source_hashes_verified=True,control_decision_alignment_verified=True,
        row_counts={**{k:len(v) for k,v in merged.items()},'controls':len(controls)},
        new_simulations=0,files=[dict(path=str(p.relative_to(OUT)),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(files)])
    jwrite(OUT/'manifest.json',manifest)
    archive=ROOT/'results/defence_ai_deepresearch_stage2_20261001.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in files+[OUT/'manifest.json']:z.write(p,'defence_ai_deepresearch_stage2_20261001/'+str(p.relative_to(OUT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for entry in manifest['files']:
            assert hashlib.sha256(z.read('defence_ai_deepresearch_stage2_20261001/'+entry['path'])).hexdigest()==entry['sha256']
    desktop=Path.home()/'Desktop'/archive.name
    if desktop.exists() and sha(desktop)!=sha(archive):
        previous_report=HERE/'stage2_verification.json'
        assert previous_report.exists() and sha(desktop)==read(previous_report)['sha256'], '異なる既存ZIPは上書きしない'
    shutil.copy2(archive,desktop);assert sha(desktop)==sha(archive)
    report=dict(status='complete',desktop=str(desktop),bytes=desktop.stat().st_size,sha256=sha(desktop),
        row_counts=manifest['row_counts'],members=len(files)+1,zip_crc_verified=True,zip_all_hashes_verified=True,
        original_package_unchanged=True,control_decision_alignment_verified=True)
    jwrite(HERE/'stage2_verification.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
