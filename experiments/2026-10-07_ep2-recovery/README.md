# EP2 193〜195の回収と検査器停止の数値診断

[回収結果](result.md)、[再開前の修正方針](next_steps.md)。原本は2026-10-07_ep2-execution/job01〜03/recovered、失敗版/summary/error1/POST lockを保存し、正式な受入4/24を変更しない。

```bash
.venv/bin/python experiments/2026-10-07_ep2-recovery/fetch.py
.venv/bin/python experiments/2026-10-07_ep2-recovery/audit.py
.venv/bin/python experiments/2026-10-07_ep2-recovery/numeric_probe.py
/usr/local/bin/python3.12 experiments/2026-10-07_ep2-recovery/numeric_probe.py
.venv/bin/python experiments/2026-10-07_ep2-recovery/seal.py
```

fetchはGETのみ。保存済み414原本を全SHA照合し、最新版/実4セル/設定/image/出力一覧/ログを比較する。KaggleがlastRunTimeを更新していたため、最新metadataは別snapshotへ保存し、元metadataを上書きしない。原本の不一致は許容しない。

auditは指定Python3.10で全6試合のゲート/物理/観測/行動/NN/hidden/RNG/masks/bytes/制限/原A/同CPU対を原票検査する。195は独立検査が成功しても、元Notebookのerror/チェック失敗と正式受入は残す。

numeric_probeは保存Actor観測の幾何演算だけをPython3.10/3.12で比較する。Agent・モデル・実NN・シミュレータを実行せず、別Pythonの提出互換性検証ではない。失敗したsum/逐次加算の差を再現する診断で、許容差を加える修正ではない。sealは全原本・消費源SHA/CSV/数値診断/件数/停止状況を照合する。
