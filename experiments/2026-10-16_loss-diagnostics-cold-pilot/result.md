# 最初の通常/記録cold1対の実行記録

2026-10-16 00:20:37 JSTにdefence-ai250保存版1（kernel138875670）を受理。
実装523938c、起動固定a0c9ee9、受理とGET監視3b7b7af。
指定の4セル/image/Private/CPU/Internet Off、Input226 v1と新版Dataset v1をAPI照合した。
L50/BM Red・seed26101501のreference/recorded各1prefixだけを同Notebookで順次実行する。

**状態：環境検査で停止し、全原本回収・独立照合済み。初回prefix開始0/2、完走0、性能標本0。**
runtimeの復元は終了したが、check_runtime.pyが参照するSubmissionAgentを準備セルに配置しておらず、
`ModuleNotFoundError: No module named 'SubmissionAgent'`で停止した。通常/記録のworkerはどちらも未開始。
提出Agentやモデルの失敗、3秒超過とは判定しない。起動前からコード実行開始まで約11分の待ちがあった。
全36出力＋API5原本、計41ファイル/4,868,163 bytesを回収し、全SHA/実版/4セル/CPU/offline/Inputを照合した。
Python監視364、スリープ防止365は終了。追加POST/後続起動なし。
失敗版のNotebook/campaign/原本/POST lockは保持し、別ディレクトリで検査用モジュール配置だけを修正する。

ユーザーからCPUは5本並列可能との報告を受領。今回の対は同CPU照合のため1 Notebook内で順次実行し、
後続実験の並列度を見直す前提として記録する。元計画のカード/seed/制限とZIP/重みは変更していない。

[独立検査結果](failure_verification.json)。修正後もseed/カード/制限を維持する。
今回の未開始2prefixを実行する修正再開であり、CPU/seedを抽選し直して成功扱いにしない。

[固定した起動条件](plan.md) / [起動情報](execution.json) / [実装・元計画](../2026-10-15_loss-diagnostics/result.md)
