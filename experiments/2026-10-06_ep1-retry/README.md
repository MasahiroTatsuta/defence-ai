# EP1検査器修正・同CPU診断の再開

変更前保存は722f42b。旧defence-ai124 v1のerror/failed/全原票/POST lockと実行コードを保持し、別の実行版・Notebook・campaignを作成した。[旧回収と根拠](../2026-10-06_ep1-recovery/result.md)を参照。

変更する実行helperはep1_verify.pyと追加reference_checks.py。元NN計算直後と行動選択後のRNGを別の時点として扱い、forward前後・warm入力取得前後・同step内Policy間・Policy後→deployを照合する。固定isDeterministic=Falseのsamplingによる乱数消費を変更しない。別プロセスの生UUIDは既存検証済み関数によるラベル/参照共有関係で比較する。元4ストリームの全正規化内容・新しい対の全NN bytes/RNG完全一致を維持し、除外時間値は既存adapter_seconds/measurement_secondsだけ。

EP1の規則、接続runtime、NN側録、validator接続、元30 helper、Agent、L50、ZIP、旧image、Input、制限と統計を維持する。run_batch/controller/remote/回収集計/start_watcherも旧版と同一SHA。旧A完走を別CPUのreadonlyと対にせず、最初のA_reference/EP1_readonly両方を同じNotebook/CPUで実行する。

読取り8戦→動作8戦→新規20seed160戦の26 Notebookを再固定。最初1対先行・原票合格後だけ次へ・最大2系統。異常で全新規開始停止/他系統回収、自動採用なし。新規slugはdefence-ai125..150が予定で、150は全段階合格時の探索最終予定。各開始直前に完全所有一覧/Input版/設定を確認、POST一度。CPU選別の自動再試行・許容誤差追加は行わない。

実原票1548推論、確率的行動のstub6推論によるcheck_nn全体、NN/乱数6異常、UUID参照5異常、実原票の診断/変更なし対の全照合と軽量9群を検査した。MacでASRC/Ray/torch/pickleを起動しない。

```bash
.venv/bin/python experiments/2026-10-06_ep1-retry/checker_regression.py
.venv/bin/python experiments/2026-10-06_ep1-retry/build.py
.venv/bin/python experiments/2026-10-06_ep1-retry/verify.py
```

開始/現在地は[開始記録](launch_result.md)。保存した実行版の監視は次のコマンドを使い、Macの電源・通信・蓋を開けた状態を維持する。通常idle sleepはcontroller生存中だけcaffeinateで抑制する。追加Save/POSTは不要。

```bash
.venv/bin/python experiments/2026-10-06_ep1-retry/start_watcher.py --launch
.venv/bin/python experiments/2026-10-06_ep1-retry/controller.py --status
```
