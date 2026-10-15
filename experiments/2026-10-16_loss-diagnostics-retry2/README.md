# Epoch型の読取りを修正したPhase1

251では環境検査とreferenceのcold prefixは完了したが、recordedがreset中に停止。
getEpoch()が返すEpochをTimeと取り違えていたため、公開origin.valueの取得へ修正した。
配布C++はEpoch.originをTT換算原点と定義し、toTTはTime引数を取るstatic関数。
変更前b14c8aa。実l50_viewの型契約スタブと配布宣言照合を追加し、軽量20群を検査する。
Agent/NN/重み/提出ZIP/カード/seed/制限/shadow規則は不変。native中立性は未確認。

[251失敗原本](../2026-10-16_loss-diagnostics-cold-retry1/result.md) /
[元実装の仕様・制限](../2026-10-15_loss-diagnostics/README.md) /
[起動と回収](../2026-10-16_loss-diagnostics-cold-retry2/plan.md)

後続はこのディレクトリのrecover.py/release_job.pyとretry2 Notebookを使用する。
今回起動するのはjob01の最初1対だけで、後続は自動起動しない。
