# submissions/

SIGNATEへ実際にアップロードした（またはアップロードする予定の）提出用zipを置く場所。
zip本体はサイズが大きくなりうる（学習済みモデルを含むと最大64MB）ため`.gitignore`対象。
**このREADMEと`log.md`だけをgit管理する。**

## 運用ルール

- 1回の提出ごとに `submissions/log.md` に「日付・ファイル名・中身の要約（どのAgents/MyAgentの
  スナップショットか）・提出理由・（分かれば）結果」を1行追記する。
- 提出用zipは `Agents/MyAgent/`（`__init__.py`・`args.json`・`config.json`＋任意の重みファイル）を
  **flat構造**（サブディレクトリなし）でzip化する。`zip_data/sample_submit.zip`と同じ構造。
- 提出前に必ずローカルDockerで`validate.py`（または`simulator/sample/scripts/R8Contest/
  MinimumEvaluation/evaluator.py`）を実行し、エラーなく完走することを確認する。
- **`submissions/`内に新しい提出用zipを生成したら、必ず`~/Desktop`にもコピーする**
  （SIGNATEへのアップロード操作をしやすくするため。ユーザー指示、2026-09-05）。
