# ユーザー指示による再アップロード3

2026-10-19。「もう一度やり直して」により新規Notebookを準備する。289 v1は再指示時点でrunning、開始SSE0。旧版が終端へ移行したことと全原本回収を確認してから次を起動する。289のPOST lockと保存版を保持する。

retry2との変更は識別用の実行名・Notebook名だけ。検査器修正/C0重み/学習コード/seed26111000〜03/replay26115001/α0・1/固定相手/各4戦32更新/同一T4 UUID/R0→R1/strict損失・勾配・Adam・priority・RNG・CPU検査を維持。本学習・性能比較・投稿は範囲外。

公式Kaggle PR1173のmaintainer説明ではpushのversionNumberはNotebook版数であり、停止APIに必要なsession IDではなく、当該IDは公開APIで取得できない。したがって版数1を停止APIへ渡さない。Kaggle画面でのStop Sessionを依頼し、その間にビルド・軽量検査・コミットを完了する。
出典: https://github.com/Kaggle/kaggle-cli/pull/1173 （2026-08-11 maintainerのコメント）
