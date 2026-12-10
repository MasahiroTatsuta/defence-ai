# LCH 設計（LC＋HG、2026-12-10、探索の初回POST前に固定）

## 1. 何を足すか
- 土台 **LC**（`submissions/learnerr0_lc_v120_20261210_experimental.zip`、SHA 27f0919d…）：L2＋E2・EVF・PD・RC。LC探索660・追試880とも `superior`、実ZIP7合格。
- 候補 **LCH**（`experiments/2026-12-10_lch-source/LCH_candidate.zip`）：LC＋HG（[HG設計](../2026-12-08_hg-design/design.md)。試合の300秒までに「相手護衛でない高く速い航跡」と「低い航跡2つ以上」を見たら、守り役を630秒を待たずに置き、高度12,000mに保たせる）。
- 根拠：HG探索660（L2 対 HGL）`superior`（M +.0338、速攻型 41→61勝/120）。LC の追試では速攻型の伸びが小さかった（52→61勝/160）。HG は BMR・A25 でほとんど働かず、L2 と同じ。
- adapter は「LCH−LC ＝ HGL−RC（HG の行だけ）」「LCH−HGL ＝ LC−RC（PD2 の直しだけ）」を行の単位で確かめた（`package.py`）。段の順は HG の adapter のまま：…E2 → Q2 → HG の引き金 → L1/L2 → HG の高度保持 → PD → RC…。L1 が HG で早く当たった行は、PD は「ほかの規則が turn を変えた」で当たらない。

## 2. 新しく確かめたこと（手元、対戦0）
- Host検査器 `lch_verify`：LC の連鎖（RC → PD → E2 → L2）の E2 と L2 の間に、HG探索の `hg_verify`（同一bytes）を挟む。LC追試の LC の実記録60試合（5相手×12、40,223行）に HG を当てはめた写し（PD も再計算）を受け入れ、改ざん13種を拒否（`../2026-12-10_lch-source/verify_checks.json`）。
- Kaggle側の規則検査 `s1_check`・外部trace `s1_probe` は LC のものに、腕 LCH（RAID_GUARD、pitch が変わってよい）と `lch_verify` を足した。実データでの確認は先頭jobの関門。

## 3. 判定（J3、HG と同じ式・閾値、比べる組だけ LC 対 LCH）
- `judge.py`（HG の judge.py の L2→LC・HGL→LCH）。M＝.32×速攻型＋.32×BMR＋.36×(B26・A25)、歯止め6つ、非劣性の幅 .02。
- 仕組みの確認：(a) 速攻型で引き金が働いた割合 ≥ .60、(b) 働いた試合の高度保持 ≥ 30行/試合、(c) 引き金＋180秒以降の守り役の高度の中央値 ≥ 10,000m。
- 先頭jobの関門：上の (a)〜(c) と、4因子（E2 20・EVF 1.0・PD 5・RC 10 行/試合）が LCH でも当たっていること。

## 4. 規模・seed・期限
| 段 | 戦数 | seed | 期限（JST） |
|---|---|---|---|
| 探索 | 660（30 unit・15job） | 28361001〜030 | 12/13 12:00 |
| 独立追試 | 880（40 unit・20job） | 28362001〜040 | 12/16 12:00 |
| 実ZIP7 | 7 | 28366001〜007 | 12/17 12:00 |
最終ZIPの凍結は 12/18 12:00。LCH が実ZIP7 まで通らなければ、最終は LC（すでに合格）。
Kaggle の枠：LCH は lock `controller_lc.lock`（E2C が譲る）。単独因子の追試（EVFC・PD2C・RCC）はユーザー判断で止めた（12/10）。
