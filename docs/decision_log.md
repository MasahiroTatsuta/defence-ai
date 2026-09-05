# 意思決定ログ

アーキテクチャ選定・環境構築方針・報酬設計など、後から「なぜそうしたか」を説明できるようにするための
記録。提出時の「創意工夫レポート」の元ネタにもなるため、都度追記する。

フォーマット: 日付 / 決定事項 / 背景・調査内容 / 選んだ理由 / 却下した選択肢とその理由

---

## 2026-09-05: ローカルでのシミュレータ実行方式をDocker(Dockerfile.cpu)に決定

**決定事項**: ローカル（Intel MacBook Pro 2019, x86_64, 8GB RAM, GPUなし）でASRCAISim1本体を
要する作業（`validate.py`実行、少数エピソードの動作確認、提出直前の最終サニティチェック）は、
`dockerfiles/Dockerfile.cpu` + `zip_data/simulator_dist.zip` 内 `dist/linux` のwhlを使う
Dockerコンテナで行う。ローカルの素のvenvには ASRCAISim1 自体はインストールしない。

**背景・調査内容**:
- `zip_data/simulator_dist.zip` の `dist/macos/asrcaisim1-2.0.1-py3-none-any.whl` を展開し、
  中の `ASRCAISim1/core/libCore.so` を `file` コマンドで確認したところ
  `Mach-O 64-bit dynamically linked shared library arm64` = **Apple Silicon専用ビルド**だった。
  README.mdにも「MacOS(Apple Silicon)用のwhlファイル」と明記されている。
- このマシンは `uname -m` → `x86_64`（Intel Core i5-8257U @ 1.40GHz）。
- 同様に `dist/linux/asrcaisim1-2.0.1-py3-none-any.whl` 内の `libCore.so` を確認すると
  `ELF 64-bit ... x86-64` で、こちらはこのMacのCPUアーキテクチャと一致する。
- `dockerfiles/Dockerfile.cpu` は Ubuntu22.04 + `dist/linux` を使う構成であり、
  Intel Mac上のDocker Desktopであればエミュレーション（Rosetta/QEMU）なしで
  ネイティブ実行できる（Apple Silicon Macだとむしろ逆にこちらがエミュレーション必須になる）。

**選んだ理由**:
- 評価環境（Linux/vCPU4/メモリ16GB/GPUなし）に最も近い実行環境を、公式に用意された
  Dockerfileでそのまま再現できる。
- アーキテクチャが一致するため、Apple Silicon MacでのDocker実行のようなエミュレーションの
  性能劣化・互換性リスクがない。

**却下した選択肢**:
- **`simulator/`以下のC++ソースをx86_64向けに自前ビルド**: Docker不要で完結するが、
  README記載のビルド手順・注意点（cmake<3.30の指定、Boost互換性など）はApple Silicon向けの
  記述のみで、Intel Mac(x86_64)でのソースビルドは未検証。非力な機種（1.4GHz Core i5/8GB RAM）
  でのビルド失敗・長時間化のリスクが高いため見送り。
- **ローカルでは非実行、Kaggle/Colabのみで動作確認**: Docker導入もビルドも不要だが、
  「ローカルで少数エピソードの動作確認を行う」という当初の開発方針（非力Mac前提の役割分担）が
  実現できなくなるため見送り。

**付随する運用上の注意**:
- Docker Desktop未導入のため、導入が別途必要（本ログ作成時点では未実施）。
- 8GB RAM機であることを踏まえ、Docker Desktopのリソース割当はCPU 2コア／メモリ3〜4GB程度に
  制限する。
- ローカルDockerは「単発〜数エピソードの動作確認」「提出直前の最終サニティチェック」専用とし、
  本番の学習（self-play等）はKaggle Notebooks（主）／Google Colab（従）で行う。

---

## 2026-09-05: torch==2.7.0 のローカル実行手段をDockerに一本化

**決定事項**: ローカルの `.venv`（pip）には `torch` をインストールしない。torchを使うコード
（HandyRLサンプル等）のローカル動作確認は、Dockerコンテナ（`Dockerfile.cpu`、`dist/linux` 由来の
`torch==2.7.0+cpu`）でのみ行う。

**背景・調査内容**:
- PyPIのJSON APIで `torch==2.7.0` の配布ファイル一覧を確認したところ、macOS向けは
  `macosx_11_0_arm64` のみで、**x86_64（Intel Mac）向けwheelが存在しない**ことを確認した
  （PyTorchは近年のバージョンでIntel Mac向けビルドの提供を終了している）。
  他の固定バージョン（tensorflow==2.13.0, pandas==2.1.4, scikit-learn==1.6.1, lightgbm==4.5.0,
  opencv-python-headless==4.11.0.86, timeout-decorator==0.5.0）はいずれもx86_64 macOS向け
  wheelが存在し、実際に `.venv` へのインストール・importに成功している。
- 代替として conda-forge には `pytorch-2.7.0` の `osx-64`（Intel Mac）向けCPUビルドが
  存在することも確認した（`cpu_generic_py310`, `cpu_mkl_py310` 等）。

**選んだ理由**:
- どのみちASRCAISim1本体の実行にはDockerが必須（前項の決定）であり、`Dockerfile.cpu` は
  torchを含む評価環境相当のライブラリ一式をLinux x86_64向けに揃えている。ここに torch専用の
  conda環境を別途追加すると、pip venv・conda venv・Dockerの3系統管理になり、初心者には
  複雑になりすぎると判断した。
- Dockerコンテナ1つを「バージョン一致を保証する唯一の環境」として扱うほうがシンプルで、
  「評価環境と異なるバージョンで動作確認しない」というルールも徹底しやすい。

**却下した選択肢**:
- **conda-forge (miniforge)を追加導入し、torch関連のみconda環境で動かす**: ネイティブに
  高速にtorchコードを試せる利点はあるが、管理する環境が増え、非力なマシン・初心者という
  前提に対して複雑さがリスクに見合わないと判断し見送った。将来的にDocker起動のオーバーヘッドが
  開発速度上の実害になった場合は再検討する。

---

## 2026-09-05: プロジェクトを `~/Desktop` から `~/dev` へ移動（iCloud同期によるファイル消失事故）

**決定事項**: プロジェクトルートを `~/Desktop/defence-ai` から、iCloud「デスクトップと
ドキュメント」同期の対象外である `~/dev/defence-ai` に移動した。以後このプロジェクトは
`~/dev/defence-ai` を正とする。

**背景・調査内容**:
- 環境構築中、`.venv`（pipのpip自体が壊れる）や `rm -rf` の部分失敗（"Directory not empty"）が
  繰り返し発生した。
- 調査の結果、このMacで **iCloud Drive「デスクトップとドキュメント」同期が有効**
  （`FXICloudDriveDesktop = 1`）であり、`brctl status` で `~/Desktop/defence-ai/.venv` 以下の
  大量の小ファイル（site-packagesの`.pyc`など数千個）が同期待ちで滞留していることを確認した。
- 最終的にiCloudが競合と判断し、`~/Desktop/defence-ai` フォルダの中身
  （`CLAUDE.md`・`.claude/`・`docs/`・`zip_data/`）が丸ごと `~/Desktop/defence-ai 2` という
  別フォルダに分離され、元の `~/Desktop/defence-ai` には `.venv` しか残らないという事故が発生した
  （データ自体は `defence-ai 2` 側に無事残っており、消失はなかった）。

**選んだ理由**:
- Python venvのような大量の小ファイルを扱う開発ディレクトリと、iCloud Desktop同期の相性が
  悪いことは広く知られている問題であり、対症療法（同期を待つ、頻繁にコミットする等）では
  再発を防げない。
- アカウント全体でiCloud「デスクトップとドキュメント」同期を無効化する案もあったが、Desktop上の
  他の個人ファイルにも影響するため見送り、プロジェクトフォルダを同期対象外の場所へ移すという
  影響範囲の小さい対処を選んだ。

**対応内容**:
- `defence-ai 2`（無事だったファイル）から `CLAUDE.md`・`.claude/`・`docs/`・`zip_data/` を
  SHA256チェックサム照合の上で `~/dev/defence-ai` にコピーし、`.venv` は作り直した
  （venvは生成物であり壊れた状態を引き継ぐ理由がないため）。
- 確認・削除の許可を得た上で、Desktop側の2つのフォルダ（`defence-ai`, `defence-ai 2`）は削除した。

**教訓**: 今後このプロジェクトに関するファイルは `~/Desktop` や `~/Documents`
（iCloud同期対象）には置かない。
