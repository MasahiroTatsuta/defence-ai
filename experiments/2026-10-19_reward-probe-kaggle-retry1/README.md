# D0最初2戦の再実行

defence-ai284保存版1。初回283の失敗と原本は別フォルダに保持し、公開C++ helperへの接続だけを修正した。

- 対象: C0対H4赤/seed26110100、通常→詳細各1戦。同一Notebook/CPU、各fresh process、cold開始。
- 固定: 元C0/H4 ZIPと重み、R0係数、3秒/7.5GiB・CPU4・offline、8カード中の先頭2枚。
- 実開始: 2026-10-19 16:17:50 JST（SSE OUT生成時刻）。Python起動ログのみの時刻と区別する。
- 軽量14群合格。ローカルでRay/ASRC/モデルを起動しない。
- watch.pyで30秒状態監視、job01/live_after_acceptanceに保存版SSEログ。POST受理前の接続403はjob01/liveに別保持。
- 完了後に全出力・保存版情報・全SHAを回収し、原票から独立検査する。
- 残6戦・新学習・性能比較は起動しない。性能標本追加0。

実行中の記録。最終結果はresult.mdとjob01/recovery_report.jsonを参照。
