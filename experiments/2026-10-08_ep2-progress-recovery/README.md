# EP2修正版の進捗回収

[回収・判断・未確認事項](result.md)。196〜198の新6戦を固定対象としてGET照合・独立原票再検査・封印した。自動監視は継続している。生のAPI snapshots/はgitignore対象、原archiveは変更しない。

fetch.pyは固定6戦のGET確認だけを行い、再POST・重複回収・新規開始・停止を行わない。既存live_verification.jsonを上書きしない。追加の回収は新しい日付/対象のフォルダで記録する。

```bash
.venv/bin/python experiments/2026-10-08_ep2-progress-recovery/audit.py
.venv/bin/python experiments/2026-10-08_ep2-progress-recovery/seal.py
```

audit.pyは既存raw_verification.jsonを上書きしない。全検査は保存JSON/NN bytesだけを指定Python3.10で照合し、ローカルの実ASRC/Ray/torch/pickle実行なし。封印結果はverification.json、6戦の要約はmatches.csv。
