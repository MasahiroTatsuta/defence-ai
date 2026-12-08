# LC の判定・seed・実行の固定（design.md 4章、LC探索の初回POSTの前）

2026-12-08 作成。[select.py](select.py) の結果（[selection.json](selection.json)）は **4因子すべて**（E2 `superior` M +.0145、EVF `noninferior` +.0183、PD `noninferior` +.0068、RC `noninferior` +.0175）。
design.md 3章の決まりどおり、LC＝L2＋E2＋EVF＋PD＋RC を作り、同じ判定J3にかける。この文書と [judge.py](judge.py)・[test_judge.py](test_judge.py) は、LC探索の初回POSTの前に固定し、以後変えない。

## 1. 候補
- 候補ZIP：[lc-source](../2026-12-06_lc-source/) の `LC_candidate.zip`（SHA は `candidate_manifest.json`）。L2 の提出ZIPとの違いは、adapter（RCL の adapter＋PD2 の直し）・s1_arm（4因子の旗）・Agent本体（LF のもの、control の hook）・reference 9つだけ。重み・設定は L2 と同一bytes。
- 手元検査（新しい対戦0）：
  - adapter：`local_checks.json`（16の部分集合の総当たり・実R0の deploy・変異5つの検出・kill された弾の回帰）。
  - Host検査器：`verify_checks.json`（EVF探索の LF の実記録40試合へ E2→PD→RC を当てはめた写しを、lc_verify の連鎖 RC→PD→E2→L2 と evf_verify が受け入れ、L2 の部分は l2_verify と一致、EVF の control の再計算は実記録と一致、改ざん10種と部分集合7つを拒否）。

## 2. 判定（judge.py）
- J3 の式（M＝.32×速攻型＋.32×BMR＋.36×遅い型、t の臨界値、非劣性の下限 −.02、歯止め6つ）は RCL の判定と同じ。
- 仕組みの確認だけを、GブロックのLCの全試合で4因子それぞれが基準以上、に替える：E2 20・EVF 1.0・PD 5・RC 10 行/試合（各因子の探索の先頭jobの関門と同じ基準）。
  見込み（写し、NN の行動が続くと仮定）は E2 85・EVF 5.9・PD 13.8・RC 22.8。
- 先頭jobの関門も同じ4つの基準を GブロックのLCの20試合で満たすこと。

## 3. 戦数・seed・実行
- 探索660（30 unit、15job）→ `superior`／`noninferior` なら独立追試880（40 unit、20job）→ 最終＝弱いほう → 実ZIP7。H は LC 対 L2。相手は HS3・HK2・BMR・B26・A25（各因子の探索と同じ bytes）。
- seed：探索 28331001〜030、追試 28332001〜040、実ZIP7 28336001〜007。実行dirの `seed_audit.py` で全保持ファイルとZIP内の項目に対して監査し、衝突0なら予約する。予約済みのほかの seed は使わない。
- slug：探索 `defence-ai-lcx<番号>`、追試 `defence-ai-lcy<番号>`。controller の lock：探索 `controller_lc.lock`（E2C・EVFC・PD2C・RCC は `controller_lc.lock` を数えて LC に枠を譲る）、追試 `controller_lcc.lock`。
- 期限：探索 2026-12-11 23:59 JST、追試 2026-12-13 23:59 JST、実ZIP7 2026-12-14 23:59 JST（凍結 12/15 23:59 JST）。

## 4. 主張しないこと
- LC の効果は未確認。因子の効果が足し算になるとは仮定しない（それを確かめるのが探索）。公開の相手に効くかも未確認。
