# EP1修正版の完了分回収・停止診断

[結果](result.md) / [次の作業条件](next_steps.md)。元実行版は [EP1 retry](../2026-10-06_ep1-retry/README.md)。今回POSTなし、ローカルASRC/Ray/torch/pickleなし。765成果物とAPI36原本を全SHA照合した。大きな原本は元campaignの各 `job*/recovered/` に保存し、最新GET応答は本ディレクトリの `job*/` に保存。これらはgitignore対象で、`verification.json` が消費原本のハッシュを固定する。

`125〜128` は保存済み原票を独立再検査し、`130` は fetch_kernel.py のGET経路で新たに全回収して検査した。`129` はAPI出力とログが空のerrorで、対戦原票を作らずAPI6原本だけを保存した。旧controller_failure/POST lock/失敗Notebook/実行helperを保持。失敗報告と回収済み報告を記録した後、`controller.step(allow_starts=False)` で状態を整合させた。

```bash
.venv/bin/python experiments/2026-10-06_ep1-progress-recovery/analyze.py
```

この再検査は全原本SHA・保存版/コード/設定・空出力での回収assert再現・段階集計を確認する。全対戦/NNの独立再検査は各jobの recovery_report.json に対応し、今回対象は1/2/3/4/6。
