# Deep Research引き渡し資料の作成

保存済み第4回ログから8条件×L50/B42の16試合を再描画する。新規対戦、学習、Agent変更は行わない。
成果物本体はgitignore対象の `results/deepresearch_20261001/`。ZIPだけをユーザー指定のDesktopへコピーする。

```bash
.venv/bin/python experiments/2026-10-01_deepresearch-package/build.py
.venv/bin/python experiments/2026-10-01_deepresearch-package/write_documents.py
.venv/bin/python experiments/2026-10-01_deepresearch-package/package.py
```

検査済み保存trace/decisionsが必要。ZIPには重み・認証・Kaggle API応答・rawの全168戦を入れず、
選択16試合の読み取り用CSV、全160戦の集計、出所SHA、PNG/MP4、既存の参考3D画面を入れる。
描画用OpenCV/Pillow等はローカル既存環境のみで使用し、提出依存は変更しない。
`--no-video` は文書/データや静止画の修正時に既存MP4を再生成しないための指定。
