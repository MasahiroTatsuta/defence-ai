# EP1の最終回収

正式対象は診断16試合＋性能比較160試合。診断は旧125/126/127/128/130の14試合と172の2試合、性能比較は173〜192の160試合。全26 Notebookの保存版1を照合する。失敗した124/129/151は別記録として保持し、正式試合へ合算しない。

- [結果と判断](result.md)
- [最終検証](verification.json)、[最新GET照合](live_verification.json)
- [原票からの独立統計](independent_statistics.json)、[seed対応差](seed_differences.csv)
- [160試合一覧](matches.csv)、[80対の結果](pair_results.csv)
- 原票再検査: raw_recheck_new_0.json、raw_recheck_new_1.json、raw_recheck_inherited_0.json

fetch.pyは既存fetch_kernel.py経由のGETで最新の保存版・実4セル・設定・image・Input・出力一覧・ログを既存回収と照合する。署名URLを記録しない。snapshots/はローカル保持、全SHAはlive_verification.jsonへ保存する。回収済み原票は元campaignのrecovered/に置く。

recheck.pyは元検証器を独立プロセスで再実行し、全ファイルSHA、全NN/ゲート/距離順位/RNG、同CPU対の介入前一致を検査する。recover.pyはvalidator原本の数値字句をDecimal50で読み、20 seedの赤青平均から対応差/SEを別計算する。3群の再検査と最新GET照合がすべて合格したときだけverification.jsonを作成する。--statistics-onlyでは最終検証を作成しない。MacでASRC/Ray/torch/pickleを起動しない。

再検査コマンド（リポジトリ直下）:

```bash
.venv/bin/python experiments/2026-10-07_ep1-final-recovery/fetch.py
.venv/bin/python experiments/2026-10-07_ep1-final-recovery/recheck.py --suite new --part 0
.venv/bin/python experiments/2026-10-07_ep1-final-recovery/recheck.py --suite new --part 1
.venv/bin/python experiments/2026-10-07_ep1-final-recovery/recheck.py --suite inherited
.venv/bin/python experiments/2026-10-07_ep1-final-recovery/recover.py
```

実験実装e55c772・前回確認111185c、元の[実行計画](../2026-10-06_ep1-mount-resumption/campaign.json)、[統計の事前固定](../2026-10-06_escort-target-ranking/validation_plan.json)。今回の回収はGETのみで、新規POST・試合・学習は行わない。
