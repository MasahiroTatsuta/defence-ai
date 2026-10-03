# TF1再開第1回8試合の開始記録

実装・検証保存 **9fd52c4**。2026-10-03 **11:15:22 JST** に新規
[masahirotatsuta/defence-ai18](https://www.kaggle.com/code/masahirotatsuta/defence-ai18) をPOST1回で開始した。
保存版1、kernel ID **136850673**。**11:16:22 JST時点running**、起動出力0件/ログ0件。
実完走追加数・性能・原票一致は未回収。

元index12〜19、seed26100211の赤青BenchMark/通常A・TF1とseed26100212の赤青H4/通常A・TF1、計8試合。
対・交互順は元160設計のまま。先頭は旧600秒上限で中断したカードを本評価として再実行する。
診断の同カード結果は本評価へ代入しない。目安1〜2時間（未実測）、Notebook上限6時間、対戦外側30分/件。
行動3秒/RSS7.5GiB/adapter0.25秒、固定L50/Agent/元30 helper/全記録を維持。

入力defence-ai4保存版2＋defence-ai11保存版1のcomplete、認証済み自分の全一覧で新規slugの空きを照合した。
POST前lock、15分以内の事前照会、要求SHA/ソースGit保存を確認し、保存実4セルSHA・CPU/Private/Internet Off/Input2点を読戻し照合成功。
POST再送・追加Import/Save & Run Allは不要。応答・原本・lockを保持する。
[事前照会](batch01_launch/preflight.json)、[開始報告](batch01_launch/launch_report.json)、[開始後検査](batch01_launch/launch_verification.json)。

本評価の検証済みは旧12完走/6対だけで、全160件までnot_evaluable。残り148件のうち今回8件実行中、140件未開始。
次は**同保存版1の成功/失敗原票をfetch_kernel.py経由で回収**して、実版/全SHA/8試合・4対と旧12件を再検査する。
成功なら累計20/160として記録し、同kernel保存版2/次の8件へ進む。未回収・不完了・エラーで次回を開始しない。
正式no_candidate_selected/固定L50/ZIP維持。探索後も採用には独立追試が必要。

```bash
.venv/bin/python experiments/2026-10-03_tf1-resumption/recover.py --batch 1
```

[実装・軽量検査・以後の開始回収手順](README.md)。ローカルfixtureの成功は実Kaggle完走の保証ではない。
