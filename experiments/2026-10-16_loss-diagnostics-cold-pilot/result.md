# 最初の通常/記録cold1対の実行記録

2026-10-16 00:20:37 JSTにdefence-ai250保存版1（kernel138875670）を受理。
実装523938c、起動固定a0c9ee9、受理とGET監視3b7b7af。
指定の4セル/image/Private/CPU/Internet Off、Input226 v1と新版Dataset v1をAPI照合した。
L50/BM Red・seed26101501のreference/recorded各1prefixだけを同Notebookで順次実行する。

**状態：実行中。初回prefixの検証0/2、完走0、性能標本0。**
途中ログと保存版出力は現時点で未公開。所要時間・中立性・3秒制限の判定は未確認。
Python監視364、スリープ防止365がGET監視・全原本回収を継続している。
実行中の再POST/再起動/後続Notebook起動はしない。POST lockと受理原本を保存済み。

ユーザーからCPUは5本並列可能との報告を受領。今回の対は同CPU照合のため1 Notebook内で順次実行し、
後続実験の並列度を見直す前提として記録する。元計画のカード/seed/制限とZIP/重みは変更していない。

終了後、実保存版・4セル・設定・全原本SHA・worker検査証拠を独立照合して結果を更新する。
失敗時も原本を回収し、CPU/seedを抽選し直して成功扱いにしない。

[固定した起動条件](plan.md) / [起動情報](execution.json) / [実装・元計画](../2026-10-15_loss-diagnostics/result.md)
