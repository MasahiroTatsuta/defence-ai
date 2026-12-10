
## 2026-12-10 22:47 JST：先頭jobの Host 検査がファイル名の書き換え漏れで止まった（再投稿なし）
- exploration_0（defence-ai-lhx1、20:38 受理）は Kaggle で44戦を完走し、全原票（856ファイル）を回収した。Host 検査 `verify.py` が `fixed_LC_Source_binding.json` を読もうとして FileNotFoundError で止まった。Notebook が書くのは `fixed_LCH_Source_binding.json`（build.py）で、LC 追試から写したときの書き換え漏れ（Host 側だけ）。
- `verify.py` のこの1か所だけを直し、`release.json` の SHA を更新して `amendments` に記録した。Kaggle 側のファイル・seed・カード・判定式・閾値は変えていない。
- 失敗の記録は `runs/exploration_0_01/recovery_done_failed_binding_name_20261210T1347Z.json` と `live/error_binding_name_20261210T1347Z.json` に残し、回収済みの原票から verify をやり直した：`all_raw_independently_verified`、44試合、先頭jobの関門（4因子の行と HG の仕組みの確認 (a)〜(c)）に合格。
