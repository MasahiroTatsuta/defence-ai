"""Record findings and freeze a next diagnostic, without policy or remote changes."""
from datetime import datetime,timezone
from pathlib import Path
import json
import analyze as a


def main():
    analysis=a.read(a.HERE/'analysis.json');inputs=a.read(a.HERE/'input_details.json');proof=a.read(a.HERE/'verification.json')
    assert proof['status']=='passed'
    matches,_=a.load();lookup={(r['seed'],r['color'],r['opponent'],r['variant']):(r,p) for r,p in matches}
    selected=[]
    for name,test,rule in [
        ('immediate_steering',lambda d:d['pair_id']==67,'only observed next-step steering divergence after first fallback'),
        ('ammo_delta_same_steering',lambda d:d['parent_changed_indices']==[17] and all(d['A_action'][0][k]==d['TF2F_action'][0][k] for k in ('turn','pitch')),'smallest pair_id with ammo-only parent delta and equal next steering'),
        ('same_input_control',lambda d:not d['parent_changed_indices'] and not d['observation_blocks'],'smallest pair_id with identical next observation excerpts')]:
        d=next(d for d in inputs['detailed_next_inputs'] if test(d));anchors={}
        for mode in ('A','TF2F'):
            row,path=lookup[(d['seed'],d['color'],d['opponent'],mode)]
            anchors[mode]=dict(path=str(path.relative_to(a.ROOT)),files_sha256=row['files_sha256'],
                score=row['score'],outcome=row['outcome'],expected_next_action=d[mode+'_action'])
        selected.append(dict(condition=name,selection_rule=rule,pair_id=d['pair_id'],seed=d['seed'],color=d['color'],
            opponent=d['opponent'],asset=d['asset'],capture_time_s=d['time_s'],A_remaining=d['A_parent'][17],
            TF2F_remaining=d['TF2F_parent'][17],anchors=anchors))
    plan=dict(schema=1,status='designed_not_implemented_not_started',hypothesis='Parent remaining-missile scalar can independently change frozen L50 output after physical fallback; causal role not yet established.',
        diagnostic_only=True,performance_samples_added=0,formal_selection='no_candidate_selected',
        source_analysis_sha256=a.sha(a.HERE/'analysis.json'),source_inputs_sha256=a.sha(a.HERE/'input_details.json'),
        source_verification_sha256=a.sha(a.HERE/'verification.json'),conditions=selected,
        paired_capture_matches=6,replay_forward_calls=12,first_gate_matches=2,first_gate_forward_calls=4,
        schedule='first A/TF2F capture pair -> raw/anchor and original replay/exact same-input checks -> remaining4 capture max2 -> remaining8 single-step replays',
        intervention=dict(target='TF2F saved NN obs parent[0,17]',value='same-time A remaining scalar recorded in condition',
            shape_and_dtype='preserve original float32 array',allowed_changed_bytes='parent column17 only; no other obs/masks/hidden/RNG/buffers/physical values',
            physically_consistent_policy_claim=False),
        per_condition_forward_calls=['A original saved snapshot','TF2F original saved snapshot','TF2F same-input repeat','TF2F parent17-only intervention'],
        gates=['old full A/TF2F physical/action/observation/result anchors exactly reproduced by read-only capture',
            'original snapshot action/hidden-after/RNG-advance exactly reproduced for A and TF2F',
            'TF2F same-input repeat exactly equal; control parent scalar unchanged must be byte-identical',
            'allow only frozen masked -inf; reject NaN/+inf/legal -inf/hidden nonfinite; preserve lossless arrays',
            'parent17 is remaining ammunition in evaluated source/config; all other input bytes unchanged',
            'do not demand intervention changes action: positive and negative results are both valid diagnostics'],
        environment=dict(docker_image=a.read(a.CAMPAIGN/'campaign.json')['docker_image'],cpu=True,internet=False,
            weight_sha256=a.read(a.CAMPAIGN/'campaign.json')['fixed_weight_sha256'],action_seconds=3.,rss_gib=7.5,
            match_seconds=1800,maximum_parallel_jobs=2,local_nn_ray_simulator_forbidden=True),
        implementation_required=['save preimplementation commit; preserve current user edits',
            'new capture/replay Notebook/helper; preserve prior snapshots/locks/results and original frozen helpers',
            'save full actual NN obs, per-Agent hidden and Python/NumPy/torch RNG before and after inference',
            'independent raw and IEEE array verification; preserve error evidence, stop new starts on failure',
            'GET-check actual image/Input versions before execution; exact replay failures are not relaxed'],
        caveats=['Cases selected after results are diagnostic only, not independent performance evidence.',
            'Restoring ammo while keeping an additional missile is deliberately inconsistent for one-input diagnosis.',
            'Do not implement a policy that hides ammo, or launch fresh performance comparisons from this evidence.',
            'Full NN performance snapshots were not captured in these 160 matches; observation logs cannot substitute.'])
    a.save('next_plan.json',plan)
    table='| 条件 | seed/陣営/相手 | 機体・時刻 | 残弾 A→TF2F |\n|---|---|---|---|\n'
    for c in selected:
        labels={'immediate_steering':'唯一の直後操縦分岐','ammo_delta_same_steering':'残弾差あり・操縦一致','same_input_control':'入力抜粋一致の陰性対照'}
        table+=f'| {labels[c["condition"]]} | {c["seed"]}/{c["color"]}/{c["opponent"]} | {c["asset"]} / {c["capture_time_s"]:g}秒 | {c["A_remaining"]:g}→{c["TF2F_remaining"]:g} |\n'
    next_text=f'''# 次の診断：残弾1値だけによるNN出力への影響

仮説は「追加射撃で減った親残弾1値が、同じ他観測/hidden/RNGの固定L50出力に影響する」。原因は未確定で、性能改善候補は選ばない。仕様固定済み・helper/Notebook未実装・未開始。新規Agent/ZIPなし。[機械可読仕様と全アンカーSHA](next_plan.json)。

全80対の初変更後に比較可能な70対/72機で射撃6値はAと一致。一方26対/27機の親入力差はparent[17]の残弾−1だけで、ミサイル観測マスクにも28機で差がある。残弾が単独原因とは断定できないため、次の1判断診断で他の入力を保持して切り分ける。

{table}
1例目は直後操縦分岐があった唯一の例。2・3例目は結果の勝敗ではなく、上記条件に該当する最小pair IDで選ぶ。事後選択なので全3条件は診断専用で、性能の独立標本へ加算しない。条件/時刻/値/全原票SHAはJSONへ固定した。

まず1例目の通常A/同じTF2Fで行動を変えない捕捉2試合をKaggle CPU別プロセスで実行する。実NN入力全体、Agent名に対応するhidden、Python/NumPy/torch RNG、元行動、推論後hiddenとRNGを保存し、既存の両原票/物理/NN行動/観測/結果を厳密再現する。観測抜粋やゼロhiddenで代用しない。側録が乱数や状態を変えないことを検査する。

その回収検査後に、保存状態からA元入力、TF2F元入力、TF2F同入力反復、TF2Fのparent[0,17]だけ同時刻A値へ置換した入力を各1回、計4回再推論する。各回のhidden/RNGは元snapshotから別コピーで復元し、前の再推論の状態を引き継がない。元行動/hidden/RNG advanceの完全再現と同入力反復を成立条件にする。全logits/hiddenは元bytesで保存し、合法maskと正常な禁止-infを区別する。

初回の原票・元再現・陰性対照が成功したら残り2例のA/TF2F計4捕捉試合を最大2系統、その全原票後に8再推論。全6捕捉/12推論。介入によって行動が変わらない結果も有効な診断とし、陽性の結果だけを次段階条件にしない。対照では同じ残弾5を入れるので全入力/行動/hidden/RNGが完全一致する必要がある。

変更を許すのはコピーしたfloat32親配列の17列目だけ。実残弾、last_action_obs、lastShotTimes、launchFlag、実ミサイル、他入力/マスク/hidden/RNGは変更しない。追加弾が飛んでいるのにNN残弾だけ戻すため、これは意図的な1入力診断で、整合的な新方策ではない。残弾を隠すAgentを実装/採用したり、ここから別勝敗を推測しない。

変更前コミット保存、元helper/Agent/L50/ZIP/旧image/制限3秒・7.5 GiB・1,800秒維持。実行前にInput実版をGET照合。POST一度/lock/異常で新規停止/別系統回収、厳密一致ゲートは維持する。CPU差や再現失敗を許容誤差変更で通さない。MacでASRC/Ray/torch/pickleを起動しない。現在の実行中/待機0、診断の実NNは未確認。
'''
    (a.HERE/'next_plan.md').write_text(next_text)
    result='''# TF2F全80対の事後診断（2026-10-05）

全160試合/80対の保存原票と171回の標的変更を解析した。追加対戦・学習・性能標本は0、TF2F不採用/正式no_candidate_selectedを維持。射撃6値を戻す処理は働いたが、実射撃と残弾・ミサイル観測・後続戦況の違いは残る。次は残弾1値の1判断診断を設計固定し、原因を切り分ける段階。[全80対の対話画面](review.html)、[全結果JSON](analysis.json)。

## 全対のスコアと生存

| 相手 | 上昇/低下/同点 | 対応差/SE | 実発射数の差 | 護衛生存へ/喪失へ |
|---|---|---|---:|---|
| H4 | 15/15/10 | +0.001947 / 0.039953 = 0.049 SE | +15 | 5/5 |
| BenchMark | 16/14/10 | +0.012930 / 0.038900 = 0.332 SE | +16 | 3/2 |

全80対は上昇31・低下29・同点20。変更71対、変更なし9対はスコア/発射数/勝敗一致。自軍護衛は8対で生存へ、7対で喪失へ変化。診断の件数や事後小集団を新しい独立標本に数えない。統計は元の20 seedで赤青平均を先に取る対応差/SEと一致し、正の2 SE未達を維持する。別seedの旧TF2平均と直接比較しない。

## 射撃6値の差はなくなったが、残弾などの入力差は残る

初変更の次NN判断で比較可能な70対/72機は、返却した射撃6値がすべてAと一致。親特徴の残りの差は26対/27機で、全27機がparent[17]の残弾1発減だけだった。実評価Agentソース/設定で、前回行動9＋位置3＋速度4＋初期弾数1の次、0始まり17列目が現在残弾と確認した。

同時に観測抜粋のミサイルmaskは28機で異なり、他機のfriend特徴も3機で異なった。maskだけが違う例も1機ある。これらは余分な実ミサイルや他機の残弾情報と整合するが、全NN入力を保存した再推論ではない。親残弾の差だけで操縦変化したとは判断しない。

次判断から変更機の操縦が変わったのは1対（26100526/Red/H4、RedF1、300秒）。A残弾2/TF2F1、turn4→9、pitch0等は同じ。その他の26機では残弾差があってもその判断の操縦は同じだった。共通記録区間の後続操縦は71変更対のうち味方全体69対・初変更機55対で分岐。NNはその後の物理や入力の違いにも反応するため、履歴入力だけでは分岐をなくせない。

残る1対（26100528/Blue/BenchMark、BlueF2）は201秒に追加射撃を受理したが、204秒のサンプルでA/TF2F両方の機体が死亡、次NN判断に存在しなかった。171変更に対し履歴返却変更170なのはこの1件で、欠損を「入力差なし」に補わない。近接発射はなく、原因/正確な死亡時刻は3秒サンプルから断定しない。

## 重複・追跡・射撃条件

171変更で同標的の既存生存飛翔弾は受信・物理とも0。共有弾除外は今回も動いていた。別機の同標的承認待ちは9判断、同時指令は7判断。最初の変更に承認待ちがあった3対は上昇1/低下2、同時指令3対は上昇1/低下1/同点1。これだけで一律禁止の改善を主張しない。

MWSありの最初の変更12対は上昇5/低下4/同点3、敵護衛から戦闘機へ切替えた最初の変更26対は11/11/4。MWSあり・護衛からの変更を禁止する根拠は不足。

全射撃指令はA907/TF2F943、実発射は783/814（差+31）。171変更を171発の追加発射へ換算しない。指令後delay＋3秒以内の同機/同標的への近接実発射がなかった変更26判断、承認後サンプルで標的追跡がなかった28判断がある。公式指令IDで対応しておらず、指令の成功/失敗や他指令への置換をこの数から断定しない。delayは初期設定の1〜5秒、実発射標的不明0。

## 大きく悪化・改善した例

最大悪化26100521/Blue/H4は差−0.552083。最初330秒の変更は敵戦闘機→別戦闘機、承認待ち/同時指令/MWS0、近接実発射334秒あり。次333秒の観測抜粋は一致しているが、336秒から入力抜粋、363秒から味方操縦が分岐。自軍護衛はTF2Fで675秒サンプルに喪失、Aは敵護衛を666秒に喪失させて勝利。これは経過の関連であり、余分な1発が護衛喪失を直接起こしたという証明ではない。

最大改善26100516/Blue/H4は差+0.594952。最初417秒の変更も戦闘機→戦闘機、承認待ち/同時指令/MWS0、近接実発射422秒あり。420秒の次入力抜粋は一致、423秒から入力、447秒から味方操縦が分岐。Aは自軍護衛を639秒に喪失、TF2Fは敵護衛を1074秒に喪失させて勝利。似た初変更条件で両方向へ大きく変わるため、悪化例だけからrange等のしきい値を選び直さない。各喪失時刻はそのvariantの全記録での最初の死亡サンプルで、共通記録の後は反事実比較しない。

## 次の単一仮説と確認範囲

次は[残弾1値だけの1判断診断](next_plan.md)。唯一の直後操縦分岐例、残弾差があるが操縦一致の最小pair ID、入力抜粋一致の最小pair IDの3条件を固定した。A/TF2Fの全観測/hidden/RNGを新たに捕捉し、TF2F親残弾1値だけA値へ戻して再推論する。物理とNNの残弾をずらすため診断専用で、残弾を隠す方策候補や性能試験を開始しない。仕様のみ固定、Notebook/helper未実装・実NN未確認。

CSVの件数/全発射・指令数、元統計の別算術、全消費原票SHA、親入力の成分、欠損1機の死亡原票を独立確認。HTMLの埋込み80対/171変更とJS構文/絞り込み/リセット/選択も成功。実ブラウザでの描画は未確認。[検証記録](verification.json)、[入力/生存内訳](input_details.json)、[全80対CSV](pairs.csv)、[全171変更CSV](changed_events.csv)。

ローカルASRC/Ray/torch/pickleの実行なし、Agent/L50/ZIP・正式採否と提出前残課題を維持。実行中/待機0。
'''
    (a.HERE/'result.md').write_text(result)
    summary='**TF2F全80対の事後診断完了（2026-10-05）**: 171標的変更・170履歴返却変更、上昇31/低下29/同点20。初変更次判断の70対/72機で射撃6値はAと一致、26対/27機で親残弾parent[17]−1だけの差、ミサイルmask28機/他機特徴3機の差も残る。直後操縦分岐1対、共通区間で味方操縦分岐69対。比較不能1機は両variantで204秒死亡サンプルを確認。既存同標的生存弾0、承認待ち9/同時7、これだけで追加禁止条件の根拠なし。実発射A783/TF2F814、護衛生存へ8/喪失へ7。全原票SHA・CSV・元統計・JS操作を検証、実ブラウザ描画未確認。次は残弾1値だけを変える3条件/6捕捉/12推論の診断仕様を固定（未実装・未開始）。追加対戦/学習/性能0、TF2F不採用/no_candidate_selected/Agent/L50/ZIP維持、実行中/待機0。以下は以前の履歴。'
    for rel,prefix in [('docs/HANDOFF.md','../'),('docs/CPU_VALIDATION_STATUS.md','../'),('kaggle_nb/notebooks/notebook_cells.md','../../')]:
        p=a.ROOT/rel;old=p.read_text();n=old.index('\n')
        p.write_text(old[:n+1]+'\n'+summary+'\n[事後診断・全80対・次の診断]('+prefix+'experiments/2026-10-05_tf2f-postmortem/result.md)。\n\n'+old[n+1:].lstrip('\n'))
    p=a.ROOT/'docs/decision_log.md'
    p.write_text(p.read_text()+'\n## 2026-10-05 — TF2F履歴差の解消と残弾差の確認、次は親残弾の単一入力診断\n\n'+summary+'\n\n全80対/171変更を偏りなく解析し、次観測のparent17以外の非射撃親値差0を確認。ただしミサイルmask等も変化するので残弾を原因確定としない。唯一の直後操縦分岐はpair67/RedF1/300秒（残弾2→1、turn4→9）。対照pair0/BlueF2/243秒（5→4、操縦一致）とpair3/RedF1/519秒（5→5、観測抜粋一致）は最小pair IDで固定し、勝敗を診断条件に使わない。全6捕捉/12再推論の仕様のみ、実装/実行/新方策/性能標本なし。元snapshot/action/hidden/RNG完全再現、禁止-inf限定許容・全bytes保持のゲートを維持する。過去TF2との別seed平均比較や事後小集団からのしきい値調整をしない。\n\n[結果と原票](../experiments/2026-10-05_tf2f-postmortem/result.md) / [次の固定仕様](../experiments/2026-10-05_tf2f-postmortem/next_plan.md)。\n')
    print('事後診断・3条件固定仕様・引き継ぎ4文書を更新')


if __name__=='__main__':main()
