# 現在地・再開先

今回の目的は半減候補のSource固定・完全seed監査/予約・CPU契約/native12の全回収検査。
正本はREADME.md、protocol.json、candidate_binding.json、budget.json、clock.json。
原研究の55h40m全工程票は開始時刻に成立せず、今回の段階だけを独立予算へ切り出した。
性能への接続は実測後の全工程再予測・固定採否・新しい実行解放票が必要。

実行器: `control.py`。新規実行時のみsafety.jsonを作り、最初のPOST前に全条件を凍結する。
起動済みの場合はPOST lock・completion・live/errorを確認し、完了済みrunnerを再起動しない。
正常監視はscriptのみ。モデルの定期起床は禁止、エラー・全完了をイベントで受ける。
全attemptは終端/全回収まで監視し、失敗・重複は性能へ加算しない。

正式選択R0・提出ZIP不変。新GPU/学習0。旧494/495別監視・CPU2予約を維持。
半減候補の性能改善・公式投稿は未実施。

2026-11-12 05:30 UTC追記: Source615/契約94/native12の全回収・独立検査とreview ZIP作成を完了。親runnerを再起動しない。後続は`../2026-11-12_half-performance/` PID56501/配下mainへ接続済み。先頭622受付。親は性能未確認のまま保持し、後続全完了は子root completion.jsonまで未認定。
