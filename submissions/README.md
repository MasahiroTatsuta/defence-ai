# submissions/

SIGNATEへ実際にアップロードした（またはアップロードする予定の）提出用zipを置く場所。
zip本体はサイズが大きくなりうる（学習済みモデルを含むと最大64MB）ため`.gitignore`対象。
**このREADMEと`log.md`だけをgit管理する。**

## 運用ルール

- 1回の提出ごとに `submissions/log.md` に「日付・ファイル名・中身の要約（どのAgentの
  スナップショットか）・提出理由・（分かれば）結果」を1行追記する。
- 提出用zipは検証対象の固定Agent（`__init__.py`・`args.json`・`config.json`＋必要なPython/重みファイル）を
  **flat構造**（サブディレクトリなし）でzip化する。`zip_data/sample_submit.zip`と同じ構造。
- 提出前にKaggle CPUの指定版環境で、**最終ZIPを展開したAgent**を`validate.py`で検査する。
  Internet Off、3秒/7.5 GiB、両陣営の完走と、保存版metadata・ZIP hashを確認する。
  ローカルDockerは予備手段。現在の検証場所は上位のAGENTS.md/RULES.mdに従いKaggleとする。
- 生成しただけのZIPは「未検証・未提出」として記録し、オフライン確認済みと混同しない。
- **`submissions/`内に新しい提出用zipを生成したら、必ず`~/Desktop`にもコピーする**
  （SIGNATEへのアップロード操作をしやすくするため。ユーザー指示、2026-09-05）。
