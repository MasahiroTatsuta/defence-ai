# Pmix本学習の全回収・独立検査完了（2026-11-05 JST）

502/Ctrain・503/Pmix各v1の3時間本学習が正常終了し、保存版全API出力と独立検査、GPU精算に合格した。完了票はmain_completion.json（2026-11-04 16:11:41 UTC）。強さの採用判定にはまだ使わない。

| 群 | 完走学習試合 | optimizer更新 | 選択checkpoint | 回収原本数 | 回収bytes |
|---|---:|---:|---|---:|---:|
| Ctrain / 502 | 109 | 13,765 | Learner-25 | 766 | 39,784,479 |
| Pmix / 503 | 127 | 14,410 | Learner-30 | 842 | 39,726,189 |

計236試合・28,175更新、1,608原本79,510,668bytes。いずれもnative strict CPU load合格、GPUはTesla T4、独立した2 UUID。共通初期シナリオ109を照合し、Source497、固定seed、通常教師、fresh R0、POST前予約、実提出セル、原票inventory、実episode/教師/replay、更新/rollout開始時計と通常drainをmain gateで検査した。選択重みSHAはCtrain=5e002c1358902c256cb751a703f221a340a0b14b931c064dde9a57867244fca8、Pmix=4dfd953beba486727f19e9a0f3f2d7738d7edaf1e44b75993586649dd494482d。

main_gate.json SHAはcf277d253540e2ceafa72cc5509f8f1103aee0a02cdd5cacb115889f1cb2c277。先行4群とSource失敗496/成功497を含む新IDスコープの全版を再監査した。GPU API累計25,098.652秒はGPUログ下限25,093.917612131秒以上で精算済み。旧GPU39,120.573秒を継承した研究累計は64,219.225秒/79,200秒。上限・旧失敗原本・旧quota起点を変更していない。

旧CPU494/495は受付不明のまま別スクリプトで監視し、今回の全回収済みスコープへ加えていない。競技投稿は未実施、固定CPU性能標本の加算は0。

後続は2026-11-04_pmix-cpu-plan/supervise.pyがmain完了を受けて別subprocessでmain gateを再実行し、両重みを候補Inputへ束縛する。資源30→探索240→通過時追試540→実ZIP7→選択ZIPと独立最終監査へ進む。統計不合格時は既検査R0を選ぶ。通常監視はスクリプト、モデルはエラーまたは全工程完了のイベントで対応する。
