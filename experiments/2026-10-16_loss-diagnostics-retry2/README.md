# Epoch型の読取りを修正したPhase1

**Phase1全件完了（2026-10-16 11:52 JST）**: 初回12/12・完走20/20・全16対一致・エラー0。
全882原本と最新8版を独立照合。保守最大2.680275秒/RSS0.872 GiB、性能追加0・適用変更0。
固定支持規則の次枝はNR1（BM赤12/青6）、LI1必要支持0。次は動作bindingと8診断、候補採用は未実施。
監視終了・実行中/回収待ち0。全8 Notebookは解除済みの実行原本であり、builderの再生成/再POSTをしない。
[全実行・原本・支持・残る範囲](../2026-10-16_loss-diagnostics-remaining/result.md)。
以下は過去の実装/初回時点の記録。

**252 v1の最初1対は全回収・独立検査合格（2026-10-16 01:18 JST）**。
初回2/12・完走0/20、保守的最大1.366850秒/RSS0.857853 GiB、NN/hidden/行動/公開乱数/物理厳密一致。
後続未開始・実行中/回収待ち0。次はこの回収ゲートを用いて残り初回10件＋完走20戦。
[実測結果・検査範囲・残る確認](../2026-10-16_loss-diagnostics-cold-retry2/result.md)。
以下の「未確認」は実装時点の記録で、全試合/実イベント/改善支持は引き続き未確認。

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
