# マウント修復確認：診断16/16と性能比較開始

[結果](result.md)。元 [再開版](../2026-10-06_ep1-mount-resumption/README.md) の自動回収/独立原票検査が172の新2診断を合格と判定し、173/174を開始した。今回はそれを最新GET・全出力SHA・基準参照/NN/段階集計で確認。旧失敗版を再実行せず、追加手動POSTなし。

```bash
.venv/bin/python experiments/2026-10-06_ep1-mount-confirmation/analyze.py
```

全139原本は元job01/recovered、最新173/174のGET応答は本ディレクトリのjob02/03。verification.jsonが消費原票と開始照合を固定する。ローカルASRC/Ray/torch/pickleなし。
