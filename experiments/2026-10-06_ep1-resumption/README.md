# EP1：空出力回収の修正と不足診断からの再開

変更前保存は120a414。旧124/129のerror・原票・POST lock・実行helper・controller_failureを保持し、別実行版を用意した。[前回回収](../2026-10-06_ep1-progress-recovery/result.md)。

確認済み14診断（125/126/127/128/130）を全対戦/NN/同CPU対の原票検査で再確認し、API・Notebook・Input版・helper・環境・重み・ZIP・失敗証拠をinheritance.jsonへ固定した。後続の開始/集計でこの原票SHAを検査し、旧129は成功へ合算しない。

新たに不足2診断（seed26100514・Blue・H4、通常A→EP1）を同Notebook/CPUで実行する。固定288秒Blue/BlueF2の入力と介入前の完全一致・独立順位・target-onlyを確認。これが合格して診断16/16になるまで性能比較を開始しない。その後は元のseed26100610..29・赤青・H4/BenchMark・交互順序の160戦を最大2系統で進める。21 Notebook、予定slug151..171。171は全診断と途中の原票検査が合格した場合の探索最終予定。

transportは空のerror/completeでもAPI6原本を保存し、実行原票がなければ成功検査へ渡さず失敗にする。archiveの例外をcontrollerのjobごとの検査内で扱い、新規POSTを止めて別系統を回収する。通信中断は別系統の回収を先に済ませ、同保存版のGETだけで続きから取得する。完了inventoryと既存API原本は変更を拒否し、部分ファイルは完成時だけ置換する。CPU選別や実行POSTの自動再試行は加えない。

EP1規則・runtime・NN側録・全8追加helper・元30 helper・run_batch・Agent/L50/ZIP/image・3秒/7.5GiB/1800秒・主H4 seed赤青対応差/SEと独立追試条件は元版と同じ。自動採用なし。ローカルASRC/Ray/torch/pickleを起動しない。

```bash
.venv/bin/python experiments/2026-10-06_ep1-resumption/verify.py
.venv/bin/python experiments/2026-10-06_ep1-resumption/start_watcher.py --launch
.venv/bin/python experiments/2026-10-06_ep1-resumption/controller.py --status
```

再検査8群は実原票継承・改ざん拒否・21 Notebook/不変helper・実129応答の空出力・部分取得・5種類の失敗/別系統回収・段階順序/POST一度・対応SEを含む。fixtureで表示される試合数は検査用で、新たな実対戦数ではない。開始は保存コミット後に一度だけ行い、追加の手動Save/POSTは不要。Macの電源・通信を維持し蓋を開けておく。

現在地は [開始記録](launch_result.md)、準備/検証は [結果](result.md)。
