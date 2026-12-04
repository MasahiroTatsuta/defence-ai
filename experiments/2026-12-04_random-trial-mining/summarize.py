"""result.json / result_escort_ready.json から、result.md に載せる表を markdown で出す（数値の書き写しの誤りを防ぐため）。"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = json.loads((HERE / 'result.json').read_text())
E = json.loads((HERE / 'result_escort_ready.json').read_text()) if (HERE / 'result_escort_ready.json').exists() else None


def fmt(d, key='b'):
    if d is None:
        return '—'
    return f"{d[key]:+.3f}±{d['se']:.3f}（t{d['t']}）"


def main():
    t = R['teams']
    print(f"陣営試合 {t['team_matches']}、行 {t['rows']}（calls との対応 {t['join_ok_rows']}）、腕別 {t['by_var']}")
    print()
    print('## 乱択の確認（全体の度数、一様からの最大のずれ）')
    print('| 成分 | n | 度数（選択肢の順） | 最大/最小（一様比） |')
    print('|---|---|---|---|')
    for k in ('turn|all', 'pitch|all', 'si|all', 'st|all', 'tgt_n1|all', 'tgt_n2|all', 'tgt_n3|all', 'turn|mws|True', 'pitch|mws|True'):
        v = R['randomization'].get(k)
        if v:
            print(f"| {k} | {v['n']} | {' '.join(f'{x:.3f}' for x in v['freq'])} | {v['max_ratio']}/{v['min_ratio']} |")
    rc = R.get('randcheck', {})
    print()
    for k, v in rc.items():
        print(f"- {k}: n={v['n']} χ²={v['chi2']} df={v['dof']} p={v['p']:.2g} Cramér's V={v['cramers_v']}")
    print()
    print('## 命中確率（相手の種別×RNorm、陣営試合の公式命中数への最小二乗）')
    sh = R['shots']
    print(f"陣営試合 {sh['team_matches']}、発射 {sh['shots']}（未観測 {sh['unobserved_shots']}）、命中 {sh['hits']}、命中率 {sh['hit_rate']}")
    print('| 区分 | 発射 | 1試合あたり | 命中確率±SE |')
    print('|---|---|---|---|')
    for k, v in sh['by_type_rnorm'].items():
        if v['shots'] > 0:
            print(f"| {k} | {v['shots']} | {v['per_match']} | {v['p_hit']:.3f}±{v['se']:.3f} |")
    print()
    print('| 役割×種別×RNorm | 発射 | 命中確率±SE |')
    print('|---|---|---|')
    for k, v in sh['by_role_type_rnorm3'].items():
        if v['shots'] > 300:
            print(f"| {k} | {v['shots']} | {v['p_hit']:.3f}±{v['se']:.3f} |")
    print()
    print('反実仮想（相手戦闘機への RNorm>r* の発射をやめる、後の別の発射は無視）:', json.dumps(sh['counterfactual_fighter_threshold'], ensure_ascii=False))
    print('勝った試合:', json.dumps(R.get('winner'), ensure_ascii=False))
    print()
    print('## 最初の射撃の機会で「撃てる」（閾値≥RNorm）になった効果（RNorm 0.05刻み×腕×役割の固定効果、試合クラスタSE）')
    print('| 区間 | n | 撃てる割合 | 指令 | 60秒の発射 | 陣営命中 | 陣営発射 | 勝ち | 得点 | 自機120秒撃墜 | 勝った試合の命中率 |')
    print('|---|---|---|---|---|---|---|---|---|---|---|')
    for k, v in R['first_opportunity'].items():
        print(f"| {k} | {v['n']} | {v['eligible_share']} | {fmt(v['lf'])} | {fmt(v['shots60'])} | {fmt(v['hits'])} | {fmt(v['launched'])} | {fmt(v['win'])} | {fmt(v['score'])} | {fmt(v['dead120'])} | {fmt(v['won_hit_rate'])} |")
    print()
    print('## 回避（自機MWS区間、最初の行）')
    e2 = R['evasion2']
    print(f"区間 {e2['episodes']}")
    for k in ('lpm_dead30', 'lpm_dead60', 'lpm_dead120', 'lpm_dead60_fine_strata', 'lpm_first3'):
        v = e2.get(k)
        if v:
            xs = [x for x in v if not x.startswith('_')]
            print(f"- {k}（n={v['_n']}、層 {v['_strata']}、平均 {v['_mean']}）: " + '、'.join(f'{x} {fmt(v[x])}' for x in xs))
    print()
    print('| away の大きさ | 機首側へ寄せた | 真っすぐ | 外側 |')
    print('|---|---|---|---|')
    tab = e2['by_away_x_side']
    for a in ('0-45', '45-90', '90-135', '135-180'):
        cells = []
        for s in ('toward', 'straight', 'outward'):
            v = tab.get(f'away{a}|{s}')
            cells.append(f"{v['dead60']:.3f}±{v['se']:.3f}（{v['n']}）" if v else '—')
        print(f"| {a}° | " + ' | '.join(cells) + ' |')
    print()
    for grp in ('by_abs_away', 'by_alt', 'by_role', 'by_var'):
        print(f'### {grp}')
        for a, v in e2.get(grp, {}).items():
            print(f"- {a}（n={v['_n']}、平均 {v['_mean']}）: toward {fmt(v['toward_nose'])}、|turn| {fmt(v['absturn'])}、pitch {fmt(v['pitchs'])}")
    et = R.get('evasion_team')
    if et:
        print()
        print(f"陣営試合の結果（各機体の最初の区間の toward の合計、n={et['team_matches']}、平均区間数 {et['mean_first_episodes']}、うち前方 {et['mean_front']}、高高度 {et['mean_high']}）:")
        for y in ('win', 'score', 'alive'):
            print(f"- {y}（平均 {et[y]['_mean']}、層 {et[y]['_strata']}）: 前方の toward 和 {fmt(et[y]['tn_front'])}、それ以外の toward 和 {fmt(et[y]['tn_other'])}、高高度の pitch {fmt(et[y]['p_high'])}、低高度の pitch {fmt(et[y]['p_low'])}")
    print()
    print('## 待機中の支援機（直前30秒の pitch の和100°あたり・|turn| の和100°あたり）')
    ids = R['idle_support']
    print(f"行 {ids['rows']}、120秒以内の撃墜 {ids['dead120']}")
    for k in ('first_stage_alt_change_m', 'x_change_m', 'own_escort_distance_change_m', 'dead60', 'dead120', 'shots_next60'):
        v = ids[k]
        print(f"- {k}（n={v['_n']}、平均 {v['_mean']}）: pitch和 {fmt(v['psum100'])}、|turn|和 {fmt(v['tabs100'])}")
    for a, v in ids.get('by_alt', {}).items():
        print(f"- 高度{a}: 撃墜120 pitch和 {fmt(v['dead120']['psum100'])}、高度変化 {fmt(v['dalt']['psum100'])}、60秒の発射 {fmt(v['shots_next60']['psum100'])}")
    if E:
        print()
        print('## 相手護衛が近いときの発射の遅れ')
        for D, v in E.items():
            print(f"- {D}: 入った機体 {v['entries']}、結果 {v['outcomes']}、遅れ {v['delay_fired']}、入った行 {v['entry_row']}")
            print(f"  役割別 {v['by_role']}、遅れ別の勝ち {v['win_by_delay']}")


if __name__ == '__main__':
    main()
