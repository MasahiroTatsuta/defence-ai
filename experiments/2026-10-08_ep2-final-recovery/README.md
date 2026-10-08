# EP2探索の全回収

[結果・不採用判断](result.md) / [次の作業](next_steps.md)。対象は成功193/194 v1と196〜225 v1、正式184戦（診断24＋性能160）。旧195 error/失敗/原本/POST lockは成功に含めない。

fetch.pyはfetch_kernel.py経由のGETのみで32保存版・実コード/image/設定・Input6版・出力一覧/ログと元archive SHAを照合する。生のAPI snapshots/はgitignore対象。旧archiveへライブmetadataを上書きせず、原本と新snapshotを分けて保存する。

recheck.pyは固定Python3.10で全原票を既存の厳密検査器から独立再検査し、保存報告との完全一致を確かめる。新30ジョブをpart0/part1、継承2ジョブを別Pythonプロセスで検査する。ローカルの実ASRC/Ray/torch/pickleは起動しない。

recover.pyはvalidatorのスコア原文をDecimal50桁で読み、赤青をseedごとに平均して対応差とSEを独立再計算する。全raw検査とGET確認が揃った後にsource/worker証拠・検証結果・CSVを封印する。--statistics-onlyは統計だけを検算し、全実験の合格を宣言しない。

```bash
.venv/bin/python experiments/2026-10-08_ep2-final-recovery/recover.py --statistics-only
```

記録済みのライブsnapshotを上書きする追加fetchや新POSTは行わない。新しい調査は別フォルダに残す。全探索は終了、独立追試は採用基準に届かないため開始しない。
