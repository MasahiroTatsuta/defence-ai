# EP1既存ログの解析

[結果](result.md) / [全80対の対話画面](review.html) / [検証](verification.json)。

analysis_plan.jsonで集計項目を固定し、元の最終回収verification.jsonから正式160試合だけを読み込む。analyze.pyが全対の射撃先・距離変化・承認待ち・実発射・護衛生存を抽出し、消費原本のSHAをsource_verification.jsonへ固定する。verify.pyは別算術で112変更の距離変化と20 seed対応SEを再計算する。追加のNNやシミュレータは使わない。

```bash
.venv/bin/python experiments/2026-10-07_ep1-postmortem/analyze.py
.venv/bin/python experiments/2026-10-07_ep1-postmortem/build_review.py
.venv/bin/python experiments/2026-10-07_ep1-postmortem/verify.py
```

生存・得点・変更数の部分集団は事後説明専用。旧失敗124/129/151と元の不採用判断、Agent・L50・ZIPを保持する。
