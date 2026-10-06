# EP1再開151の空出力失敗を回収

[結果](result.md)。実行修正と8群の検査は [再開版](../2026-10-06_ep1-resumption/README.md)。本回収はGETのみ、同slugへの再POSTなし、ローカルASRC/Ray/torch/pickleなし。

```bash
.venv/bin/python experiments/2026-10-06_ep1-resumption-recovery/analyze.py
```

API6原本は元実行版のjob01/recovered、最新GET応答は本ディレクトリ。verification.jsonにSHAを保存。原票のない対戦を成功・エラー0・性能値へ補完しない。
