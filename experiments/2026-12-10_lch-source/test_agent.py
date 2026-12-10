"""LCH adapter の手元検査（行の単位の同一性）。新しい対戦0。native互換性・行動は先頭jobの全行再計算（lch_verify）で確かめる。
(1) LCH の adapter − LC の adapter ＝ HGL の adapter − RC の adapter（HG の関数と段だけ。HG の手元検査 3,456 系列・17,280 行で確かめた差）。
(2) LCH の adapter − HGL の adapter ＝ LC の adapter − RC の adapter（PD2 の直しだけ。LC・PD2 の手元検査で確かめた差）。
(3) 2つの差の塊は重ならない（HG の塊と PD2 の塊が別の行の範囲）。HG の段は RAID_GUARD が無い・false なら行動・判断を変えない（HG の手元検査 (2)）。
(4) helpers の判断モジュールは、adapter・arm・hg_reference 以外は LC の提出ZIPの同名memberと同一bytes。hg_reference は HGL の候補ZIPと同一bytes。
(5) arm の旗＝LC の旗＋RAID_GUARD=True。
(6) 参照元の手元検査（HG：local_checks・verify_checks、LC：lc-source の local_checks・verify_checks、LC実ZIP7）が合格。
出力 local_checks.json。"""
import ast,difflib,hashlib,zipfile
from common import HERE,ROOT,save,sha,read
import package as P


def blocks(a,b):
    a=a.decode().splitlines(True);b=b.decode().splitlines(True)
    return [(i1,i2) for o,i1,i2,j1,j2 in difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes() if o!='equal']


def main():
    lc=P.members_of(P.LC_ZIP);hg=P.members_of(P.HG_ZIP);rc=P.members_of(P.RC_ZIP)
    ad=(HERE/'helpers/s1_adapter.py').read_bytes();arm=(HERE/'helpers/s1_arm.py').read_bytes()
    out={}
    out['lch_minus_lc_equals_hgl_minus_rc']=P.changes(lc['s1_adapter.py'],ad)==P.changes(rc['s1_adapter.py'],hg['s1_adapter.py'])
    out['lch_minus_hgl_equals_lc_minus_rc']=P.changes(hg['s1_adapter.py'],ad)==P.changes(rc['s1_adapter.py'],lc['s1_adapter.py'])
    hb=blocks(rc['s1_adapter.py'],hg['s1_adapter.py']);pb=blocks(rc['s1_adapter.py'],lc['s1_adapter.py'])
    out['blocks_disjoint']=all(b[1]<=a[0] or a[1]<=b[0] for a in hb for b in pb) and len(pb)==2
    out['other_helpers_equal_LC']=all(p.read_bytes()==lc[p.name] for p in (HERE/'helpers').glob('*.py') if p.name not in ('s1_adapter.py','s1_arm.py','hg_reference.py'))
    out['hg_reference_equal_HGL']=(HERE/'helpers/hg_reference.py').read_bytes()==hg['hg_reference.py']
    out['arm_flags']=P.flags_of(arm.decode())==dict(P.flags_of(lc['s1_arm.py'].decode()),RAID_GUARD=True)
    refs={'hg-source/local_checks':ROOT/'experiments/2026-12-08_hg-source/local_checks.json','hg-source/verify_checks':ROOT/'experiments/2026-12-08_hg-source/verify_checks.json',
          'lc-source/local_checks':ROOT/'experiments/2026-12-06_lc-source/local_checks.json','lc-source/verify_checks':ROOT/'experiments/2026-12-06_lc-source/verify_checks.json'}
    out['reference_checks_passed']={k:read(v)['status']=='passed' for k,v in refs.items()}
    out['lc_zip7_passed']=read(ROOT/'experiments/2026-12-10_lc-zip7/analysis.json')['verdict']=='actual_ZIP7_passed'
    ok=all(v for k,v in out.items() if isinstance(v,bool)) and all(out['reference_checks_passed'].values())
    assert ok,out
    save(HERE/'local_checks.json',dict(status='passed',checks=out,adapter_sha256=sha(HERE/'helpers/s1_adapter.py'),arm_sha256=sha(HERE/'helpers/s1_arm.py'),
         test_sha256=sha(HERE/'test_agent.py'),not_checked='native behaviour on Kaggle; checked by the first job of the exploration (full row recomputation by lch_verify)',posts=0))
    print('passed',out)


if __name__=='__main__':main()
