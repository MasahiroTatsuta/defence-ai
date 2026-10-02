"""生成物を照合・説明・ZIP化し、同じZIPだけをDesktopへコピーする。"""
import collections
import csv
from datetime import datetime, timezone
import hashlib
import html
from html.parser import HTMLParser
import json
import math
from pathlib import Path
import re
import shutil
import statistics
import zipfile

import cv2
from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'results/deepresearch_20261001'
FRESH=ROOT/'experiments/2026-09-30_b42-l50-fresh'


def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write_json(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def rows(p):
    with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write_csv(p,rs):
    keys=list(dict.fromkeys(k for r in rs for k in r))
    with Path(p).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rs)


def make_context():
    history={
        'previous_guard_result.md':'experiments/2026-09-25_guard-comparison/result.md',
        'previous_evasion_confirmation.md':'experiments/2026-09-26_evasion-confirmation/result.md',
        'previous_h4_overnight.md':'experiments/2026-09-16_h4-overnight/result.md',
        'h4_mixed_training_result.md':'experiments/2026-09-28_h4-gpu-comparison/result.md',
        'numeric_diagnostic_result.md':'experiments/2026-09-29_h4-numeric-diagnostics/diagnostic_result.md',
    }
    provenance=[]
    for dest,source in history.items():
        shutil.copy2(ROOT/source,OUT/'context'/dest)
        provenance.append(dict(file='context/'+dest,source=source,source_sha256=sha(ROOT/source)))
    run=FRESH/'recovered'/read(FRESH/'part4_recovery_report.json')['run_id']
    summary=read(run/'summary.json')
    row=next(r for r in summary['matches'] if r['candidate']=='L50' and r['seed']==26093027 and r['color']=='Red' and r['opponent']=='H4')
    for name in ('model_config.json','R8ContestTorchNNSampleForHandyRL.py'):
        source=run/'payload/eval/SubmissionAgent'/name
        assert sha(source)==row['provenance']['agent_files'][name]
        shutil.copy2(source,OUT/'context'/name)
        provenance.append(dict(file='context/'+name,source=str(source.relative_to(ROOT)),source_sha256=sha(source)))
    source=ROOT/'simulator/user_plugins/BasicAgentUtility/src/util/MissileRangeUtility.cpp'
    shutil.copy2(source,OUT/'context/MissileRangeUtility_source_reference.cpp')
    provenance.append(dict(file='context/MissileRangeUtility_source_reference.cpp',
        source=str(source.relative_to(ROOT)),source_sha256=sha(source),
        limitation='ローカル配布ソースの参照。実行wheelの機械語との同一性をこの資料作成で検証していない。'))
    # 旧版で一度生成した平置き動画がある場合だけ、HTMLの正しい相対位置へ移す。
    (OUT/'reference_3d/media').mkdir(exist_ok=True)
    for name in ('l50_multiview.mp4','b42_multiview.mp4'):
        old=OUT/'reference_3d'/name
        if old.exists():
            assert sha(old)==sha(OUT/'reference_3d/media'/name)
            old.unlink()
    note='''# 過去の案と採点の確認\n\nこのフォルダは根拠資料です。古い文書には実行前の履歴も残るため、最新の回収見出しと以下の確定状況を優先してください。相対リンクは原リポジトリの参照で、ZIPにその全原本は含みません。\n\n- 単純1機帰投120/90km：選択4条件の診断で基準.572167対候補.522701。採用せず。守備一般が無効という証拠ではない。\n- 回避上書き一律OFF：独立80戦で対応差−.162810±SE.045082（−3.61SE）、不採用。学習方策の回避自体を全て無効化した実験ではない。\n- H4全4機迂回/中央2機守備：各200戦で基準.61356、全機迂回.22371、中央守備.54146、不採用。今回のRL重み比較とは合算しない。\n- 射撃しきい値.5固定：診断4条件で33→44発でも平均低下、敵E向け攻撃が消えた条件あり。不採用。\n- B42のH4混合学習：学習時間/更新数の違いとNaN停止履歴あり。本160戦は固定重みの比較で、相手分布だけの因果実験ではない。\n\n`actual_match_rulers.json`はmanagerで実際に選ばれたRulerのみ、`actual_evaluated_agent_config.json`はC01自軍L50の設定です。`agent_config.json`/モデルコードも実InputのSHAと一致を検査しました。\n\n正規化scoreは`evaluated_fight.py`、RNormの定義の参照は`MissileRangeUtility_source_reference.cpp`。後者はローカル配布ソースで、実行wheelの機械語との同一性を今回検証したものではありません。\n\n学習の実際の報酬・全ハイパーパラメータ・方策logit・レーダー実姿勢は、この資料だけでは全て確定できません。報酬改善案や記憶変更案の実装前には、該当重みの学習runの設定を追加回収して照合してください。モデルの構造は同梱model_config/HandyRLモデルコードで確認します。\n'''
    (OUT/'context/README.md').write_text(note)
    write_json(OUT/'context/history_source_manifest.json',provenance)


def validate_data():
    allrows=rows(OUT/'data/all_160_results.csv');assert len(allrows)==160
    assert len({tuple(r[k] for k in ('candidate','opponent','seed','color')) for r in allrows})==160
    stats=read(OUT/'context/formal_160_statistics.json')
    assert stats['error_matches']==0 and stats['evaluation_matches']==160
    for candidate in ('L50','B42'):
        for opp in ('H4','BenchMark'):
            group=[r for r in allrows if r['candidate']==candidate and r['opponent']==opp]
            seeds=collections.defaultdict(list)
            for r in group:seeds[r['seed']].append(float(r['score']))
            assert len(seeds)==20 and all(len(a)==2 for a in seeds.values())
            values=[statistics.mean(v) for v in seeds.values()]
            orig=stats['groups'][candidate][opp]['seed_balanced_score']
            assert math.isclose(statistics.mean(values),orig['mean'],abs_tol=1e-12)
            assert math.isclose(statistics.stdev(values)/math.sqrt(20),orig['se'],abs_tol=1e-12)
    cases=read(OUT/'data/selected_16_diagnostics.json');assert len(cases)==16
    flat=[];decomp=[]
    for s in cases:
        source=ROOT/s['source_directory']
        for name,digest in s['source_files_sha256'].items():assert sha(source/name)==digest
        ds=rows(OUT/'data'/f'{s["case"]}_{s["candidate"]}'/'decisions.csv')
        assert len(ds)==sum(s['gate_reason_counts'].values())
        assert sum(d['fire_accepted']=='True' for d in ds)==s['accepted_fire_commands']
        events=rows(OUT/'data'/f'{s["case"]}_{s["candidate"]}'/'events.csv')
        own=[e for e in events if e['kind']=='missile_launch' and e['asset'].startswith(s['color']+'/')]
        assert len(own)==s['actual_launches']
        for a in s['per_asset']:
            matches=[e for e in own if e['asset']==a['asset']]
            assert len(matches)==a['actual_launches']
            assert a['initial_ammo']-a['terminal_ammo']==a['actual_launches']
            flat.append(dict(case=s['case'],candidate=s['candidate'],color=s['color'],opponent=s['opponent'],
                asset=a['asset'],initial_ammo=a['initial_ammo'],actual_launches=a['actual_launches'],
                enemy_escort_launches=a['enemy_escort_launches'],first_launch_s=a['first_launch_s'],last_launch_s=a['last_launch_s'],
                terminal_alive=a['terminal_alive'],terminal_ammo=a['terminal_ammo'],
                **a['gate_reason_counts']))
        physical=rows(OUT/'data'/f'{s["case"]}_{s["candidate"]}'/'trajectories.csv')
        initial=[r for r in physical if r['kind']=='fighters' and float(r['time_s'])==0]
        final=[r for r in physical if r['kind']=='fighters' and float(r['time_s'])==s['duration_s']]
        assert len(initial)==len(final)==10
        owncolor=s['color'];other='Blue' if owncolor=='Red' else 'Red'
        initammo=sum(int(r['ammo']) for r in initial if r['team']==owncolor)
        aliveammo=sum(int(r['ammo']) for r in final if r['team']==owncolor and r['alive']=='True')
        allammo=sum(int(r['ammo']) for r in final if r['team']==owncolor)
        assert initammo-allammo==s['actual_launches']
        killed=5-sum(r['alive']=='True' for r in final if r['team']==other)
        denominator=initammo-aliveammo
        proxy=killed/denominator if denominator else 0
        timebonus=.1*(1 if s['duration_s']<900 else max(0,2-s['duration_s']/900))
        predicted=.6+.3*proxy+timebonus
        if s['outcome']=='win':assert math.isclose(predicted,s['score'],abs_tol=1e-12)
        decomp.append(dict(case=s['case'],candidate=s['candidate'],outcome=s['outcome'],score=s['score'],
            initial_ammo=initammo,actual_launches=s['actual_launches'],alive_terminal_ammo=aliveammo,
            score_denominator=denominator,unfired_ammo_on_lost_aircraft=allammo-aliveammo,
            opposing_assets_lost=killed,score_hit_rate_proxy=proxy,time_bonus=timebonus,
            note='勝者のscoreに使う値。物理的命中率ではない。敗者/引分へ同じ式を適用しない。'))
    for case in {s['case'] for s in cases}:
        pair=[s for s in cases if s['case']==case]
        assert len(pair)==2 and pair[0]['initial_state_sha256']==pair[1]['initial_state_sha256']
    write_csv(OUT/'data/shooting_by_aircraft.csv',flat)
    write_csv(OUT/'data/score_decomposition.csv',decomp)
    return dict(evaluation_matches=160,selected_matches=16,matched_initial_states=8,
        selected_aircraft=64,source_hashes_verified=True,formal_seed_statistics_recomputed=True,
        own_launches_vs_ammo_verified=True,winning_score_formula_verified=True)


def make_html():
    cards=[]
    for cid in [f'C{i:02}' for i in range(1,9)]:
        candidates=[r for r in rows(OUT/'data/case_index.csv') if r['case']==cid]
        title=html.escape(candidates[0]['purpose'])
        summary=' / '.join(f'{r["candidate"]}: {r["outcome"]}、発射{r["actual_launches"]}' for r in candidates)
        cards.append(f'<article><h3>{cid} {title}</h3><p>{summary}</p><a href="videos/{cid}_paired_fixed_views.mp4">比較動画を開く</a> · <a href="images/{cid}_contact_sheet.png">時刻付き一覧</a><img loading="lazy" src="images/{cid}_contact_sheet.png" alt="{cid}比較一覧"></article>')
    doc='''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>空戦AI Deep Research準備</title><style>
body{font-family:system-ui,sans-serif;margin:0;background:#101b2a;color:#edf3fb;line-height:1.7}main{max-width:1150px;margin:auto;padding:32px}h1{font-size:32px}h2{margin-top:35px}a{color:#8dceff}section,article{background:#1b2c42;padding:22px;border-radius:14px;margin:18px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(370px,1fr));gap:15px}img{width:100%;margin-top:12px}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #49607b;padding:12px;text-align:left}.start{border:1px solid #62be9b}code{background:#0c1929;padding:2px 5px}small{color:#b6c9dd}button{border:0;background:#84bfff;color:#11243b;padding:12px;border-radius:8px;cursor:pointer}pre{white-space:pre-wrap;font:16px/1.7 system-ui}summary{cursor:pointer;color:#8dceff}</style><main>
<h1>空戦AIの「撃たない」を調べる資料</h1><p>8条件・16試合の比較、観測/判断ログ、調査プロンプト。2026-10-01。新しい対戦・学習は行っていません。</p>
<section class="start"><h2>最初の操作</h2><ol><li>ChatGPTの <b>Work</b> を選ぶ。</li><li>入力欄の下で <b>GPT-6.1 Sol / Medium</b> を選ぶ。選択できない場合は提供されているSol系・標準思考量で開始。</li><li><code>upload_first</code> の <b>RESEARCH_BRIEF.txt / EVIDENCE_REPORT.txt / case_index.csv / PNG2枚</b> を添付。</li><li><a href="prompts/01_OBSERVE.txt">観察プロンプト</a>の本文をコピーして送信。</li><li>追加条件は必要なものだけ観察し、同じ会話で <b>Deep Research</b> を選んで<a href="prompts/03_DEEP_RESEARCH.txt">調査プロンプト</a>を送る。設定できれば6.1 Sol / Highで1回。</li></ol><p>詳しくは<a href="01_CHATGPT_GUIDE.txt">初心者向けガイド</a>。動画を直接読めると仮定せず、読めた資料を冒頭に列挙させます。</p></section>
<section><h2>省エネの設定</h2><table><tr><th>作業</th><th>設定</th></tr><tr><td>観察、比較、実験表</td><td>Work / 6.1 Sol / Medium</td></tr><tr><td>書式だけの修正</td><td>Work / Luna / Low</td></tr><tr><td>文献調査と改善案</td><td>Deep Research / 6.1 Sol / Highを選べる場合。まず1回</td></tr><tr><td>残る矛盾の検討</td><td>Astra / High、未解決の論点だけ</td></tr></table><p>最初からMax/Ultraに上げず、少量の画像と要約から始めます。実消費電力は測っていません。</p><small><a href="https://learn.chatgpt.com/docs/models">公式：モデル/Reasoning</a> · <a href="https://learn.chatgpt.com/docs/web-search">公式：Deep Research</a></small></section>
<section><h2>成功例の発射内訳</h2><p>RedF1=1発、F2=2発、F3=2発、F4=5発。F2は400秒、F3は613秒が最後の発射。敵Eへの4発はF4のみ。観測/選択/距離条件を分けて確認します。</p><p><a href="02_EVIDENCE_REPORT.txt">実測と限界</a> · <a href="03_VIEWS_AND_CASES.txt">必要な試合・方向</a> · <a href="04_NEXT_SIMULATIONS.txt">次のシミュレーション案</a> · <a href="05_DATA_DICTIONARY.txt">CSVの読み方</a></p></section>
<h2>固定3方向と射撃判断の比較動画</h2><p>左右は同じ条件のL50/B42。上空x/y・側面y/高度・自軍E付近を同時表示。24倍速。自軍Blueの条件もあります。先に終了した側は最終状態を保持します。</p><div class="grid">'''+''.join(cards)+'''</div>
<section><h2>近接や見る方向を自由に変える</h2><p>C01は<a href="reference_3d/comparison.html">自由操作3D比較画面</a>、<a href="reference_3d/media/l50_multiview.mp4">L50の多方向動画</a>、<a href="reference_3d/media/b42_multiview.mp4">B42の多方向動画</a>も同梱。機体は汎用参考外観、バンクは推定です。実姿勢やレーダーFOVの根拠にはしません。</p></section>
<section><h2>プロンプトの順</h2><p><a href="prompts/01_OBSERVE.txt">①観察</a> → <a href="prompts/02_COMPARE_MORE.txt">②追加比較</a> → <a href="prompts/03_DEEP_RESEARCH.txt">③調査</a> → <a href="prompts/04_EXPERIMENT_PLAN.txt">④実験計画</a></p><p>このZIPの16試合は診断用に選択した例です。性能の採否は全160戦の正式統計を使用。固定L50/提出ZIPは維持しています。</p></section></main></html>'''
    (OUT/'START_HERE.html').write_text(doc)


class Links(HTMLParser):
    def __init__(self):super().__init__();self.paths=[]
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k in ('src','href') and v and not v.startswith(('http:','https:','data:','#')):self.paths.append(v)


def validate_media():
    for p in [OUT/'START_HERE.html',OUT/'reference_3d/comparison.html']:
        parser=Links();parser.feed(p.read_text())
        for link in parser.paths:assert (p.parent/link).is_file(),(p,link)
    pngs=list((OUT/'images').glob('*.png'))
    for p in pngs:
        with Image.open(p) as im:im.verify()
    videos=list((OUT/'videos').glob('*.mp4'))+list((OUT/'reference_3d/media').glob('*.mp4'))
    assert len(videos)==10
    results=[]
    for p in videos:
        cap=cv2.VideoCapture(str(p));assert cap.isOpened()
        n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));fps=cap.get(cv2.CAP_PROP_FPS)
        w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        for position in (0,n//2,n-1):
            cap.set(cv2.CAP_PROP_POS_FRAMES,position);ok,frame=cap.read();assert ok and frame.shape[:2]==(h,w)
        cap.release();results.append(dict(file=str(p.relative_to(OUT)),frames=n,fps=fps,width=w,height=h,seconds=n/fps))
    return dict(png_count=len(pngs),videos=results,all_video_start_middle_end_decoded=True,html_local_links_valid=True)


def main():
    make_context();data=validate_data();make_html();media=validate_media()
    files=[p for p in OUT.rglob('*') if p.is_file() and p.name!='manifest.json']
    assert not any(p.suffix.lower() in ('.pth','.pt','.zip','.whl') or p.name.startswith('.env') for p in files)
    assert not any(p.is_symlink() for p in files)
    suspicious=[r'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY',r'Authorization\s*:\s*Bearer\s+[A-Za-z0-9._-]{12,}',
                r'\bsk-[A-Za-z0-9_-]{24,}',r'KAGGLE_API_TOKEN\s*=\s*["\x27]?[A-Za-z0-9_-]{20,}']
    for p in files:
        if p.suffix in ('.md','.txt','.json','.csv','.html','.py','.cpp'):
            text=p.read_text(encoding='utf-8-sig')
            assert not any(re.search(pattern,text) for pattern in suspicious),('secret-like text',str(p.relative_to(OUT)))
    manifest=dict(created_utc=datetime.now(timezone.utc).isoformat(),purpose='ASRCAISim1 virtual competition Deep Research handoff',
        new_simulations_executed=0,policy_weights_changed=False,deep_research_executed=False,
        sources=read(OUT/'data/selected_16_diagnostics.json'),
        generated_by={p.name:sha(p) for p in [HERE/'build.py',HERE/'write_documents.py',HERE/'package.py']},
        verified=data,media=media,files=[dict(path=str(p.relative_to(OUT)),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(files)],
        note='manifest itself excluded from inner hashes; source paths refer to original repository; selected cases are diagnostic, not random performance sample')
    write_json(OUT/'manifest.json',manifest)
    name='defence_ai_deepresearch_20261001.zip';archive=ROOT/'results'/name
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(files+[OUT/'manifest.json']):z.write(p,'defence_ai_deepresearch_20261001/'+str(p.relative_to(OUT)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert len(z.infolist())==len(files)+1
        for entry in manifest['files']:
            assert hashlib.sha256(z.read('defence_ai_deepresearch_20261001/'+entry['path'])).hexdigest()==entry['sha256']
    desktop=Path.home()/'Desktop'/name
    if desktop.exists() and sha(desktop)!=sha(archive):
        desktop=desktop.with_name(desktop.stem+'_'+datetime.now().strftime('%H%M%S')+desktop.suffix)
    shutil.copy2(archive,desktop);assert sha(archive)==sha(desktop)
    report=dict(status='complete',archive=str(archive),desktop=str(desktop),bytes=archive.stat().st_size,
        sha256=sha(archive),members=len(files)+1,source=data,media=media,
        zip_crc_verified=True,all_archived_files_hash_verified=True,desktop_hash_verified=True,
        excluded='credentials, API responses, wheels, model weights, submission zip')
    write_json(HERE/'verification.json',report)
    print(json.dumps({k:report[k] for k in ('status','desktop','bytes','sha256','members')},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
