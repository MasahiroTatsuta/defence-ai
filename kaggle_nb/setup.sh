#!/usr/bin/env bash
# =============================================================================
# Kaggle Notebook 上に ASRCAISim1 の実行環境を作る。
#
#   validate モード(既定): validate.py で対戦を回すのに必要な最小構成。CPUセッション向け。
#   train    モード      : 上記 + ray/HandyRL の学習に必要なもの。GPUセッション向け。
#
# 使い方(Kaggle Notebookのセルから):
#   !bash /kaggle/working/defence-ai/kaggle_nb/setup.sh validate
#   !bash /kaggle/working/defence-ai/kaggle_nb/setup.sh train
#
# 前提:
#   - Kaggle Dataset に simulator_dist の `dist/linux/` 一式(whl + requirements.txt)を
#     アップロードしておくこと。`zip_data/` と `dist/` は .gitignore 対象で
#     リポジトリには入っていないため。スクリプトが /kaggle/input 配下から自動検出する。
#   - Notebook の Internet を ON にしておくこと(pip と git clone のため)。
#     提出前の最終サニティチェックでは逆に OFF にして、評価環境の
#     「インターネットアクセス不可」制約を検証する。
#
# 背景と経緯は docs/decision_log.md (2026-09-05〜06 のエントリ) を参照。
# =============================================================================
set -euo pipefail

MODE="${1:-validate}"
REPO_DIR="${REPO_DIR:-/kaggle/working/defence-ai}"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DIST_MANIFEST="${DIST_MANIFEST:-${SCRIPT_DIR}/distributions/v1.1.0.json}"
# venv は /kaggle/working の外に置く。working配下だと Save Version のたびに
# 数GBの venv が出力に含まれてしまうため。
VENV_DIR="${VENV_DIR:-/tmp/venv310}"
PY310="${PY310:-/usr/bin/python3.10}"

echo "=== mode=${MODE} repo=${REPO_DIR} venv=${VENV_DIR} ==="

# -----------------------------------------------------------------------------
# 1. Python 3.10 を用意する
#
# Kaggle の既定実行環境は Python 3.12 だが、asrcaisim1 wheel の libCore.so は
# Python 3.10 専用ビルドなので 3.12 では import できない。
# システムに元からある /usr/bin/python3.10 を virtualenv で切って使う。
# (venv 標準モジュールは python3.10-venv の apt 取得が 404 で失敗するため使わない。
#  ensurepip 非依存の virtualenv パッケージを使う。)
# -----------------------------------------------------------------------------
if [ ! -x "${PY310}" ]; then
    echo "ERROR: ${PY310} が見つかりません。" >&2
    echo "  Kaggleのベースイメージが変わった可能性があります。" >&2
    echo "  'ls /usr/bin/python3.*' で利用可能なバージョンを確認してください。" >&2
    exit 1
fi
echo "--- python3.10: $(${PY310} -V)"

# virtualenv は「実行中の python(Kaggle既定の3.12)」に入れ、`-p` で 3.10 を指定して
# 3.10 の venv を作る。python3.10 側に virtualenv を入れて `python3.10 -m virtualenv`
# とやると "No module named virtualenv" で失敗する(2026-09-09 に踏んだ)。
HOST_PY="$(command -v python3 || command -v python)"
if [ ! -x "${VENV_DIR}/bin/python" ]; then
    rm -rf "${VENV_DIR}"
    "${HOST_PY}" -m pip install -q virtualenv
    "${HOST_PY}" -m virtualenv -q -p "${PY310}" "${VENV_DIR}"
fi
PY="${VENV_DIR}/bin/python"
if [ ! -x "${PY}" ]; then
    echo "ERROR: venv の作成に失敗しました: ${PY}" >&2
    exit 1
fi
echo "--- venv: $(${PY} -V)"
"${PY}" -m pip install -q --upgrade pip

# -----------------------------------------------------------------------------
# 2. Kaggle Dataset から dist/linux 一式を探す
# -----------------------------------------------------------------------------
DIST_DIR="${DIST_DIR:-}"
DIST_ARGS=(--manifest "${DIST_MANIFEST}" --root /kaggle/input)
if [ -n "${DIST_DIR}" ]; then
    DIST_ARGS+=(--directory "${DIST_DIR}")
fi
DIST_DIR="$("${PY}" "${SCRIPT_DIR}/distribution.py" "${DIST_ARGS[@]}")"
echo "--- wheels: ${DIST_DIR}"

# -----------------------------------------------------------------------------
# 3. 評価環境と同じバージョンの依存を入れる
#
# バージョンは CLAUDE.md 「3. 評価環境の仕様(絶対厳守)」と一致させること。
# ここからズレると「ローカルは動くのに本番で動かない」事故になる。
# -----------------------------------------------------------------------------
# dist/linux/requirements.txt は whl のファイル名を並べているだけで、依存の
# バージョンを一切固定していない。そのため素直に入れると pip が全ての推移的依存を
# 最新に解決してしまう。Phase2(2026-09-06)の実行ログでは torch 2.14.0 / pandas 2.3.3 が
# 入っており、評価環境の torch 2.7.0 / pandas 2.1.4 と食い違っていた。
# → whl を入れた「後」に、評価環境の指定バージョンへ強制的に揃える。
echo "--- installing ASRCAISim1 wheels"
# 同名・同版wheelの古いインストールを残さない。依存の一括再インストールは避け、
# 先に通常解決し、配布wheel9個だけをno-depsで強制更新する。
( cd "${DIST_DIR}" && "${PY}" -m pip install -q -r requirements.txt )
DIST_WHEELS=()
while IFS= read -r wheel_name; do
    DIST_WHEELS+=("${DIST_DIR}/${wheel_name}")
done < <("${PY}" -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["wheels"]))' "${DIST_MANIFEST}")
"${PY}" -m pip install -q --force-reinstall --no-deps "${DIST_WHEELS[@]}"

echo "--- 評価環境の指定バージョンへ揃える (CLAUDE.md 3.評価環境の仕様)"
if [ "${MODE}" = "train" ] && [ "${CUDA:-1}" = "1" ]; then
    # 学習は GPU を使うので CUDA ビルドの torch
    "${PY}" -m pip install -q torch==2.7.0
else
    "${PY}" -m pip install -q torch==2.7.0 --index-url https://download.pytorch.org/whl/cpu
fi
"${PY}" -m pip install -q \
    pandas==2.1.4 \
    scikit-learn==1.6.1 \
    lightgbm==4.5.0 \
    timeout-decorator==0.5.0 \
    opencv-python-headless==4.11.0.86

# 診断用。kaggle_nb/plot_match.py が戦況図を描くのに使う(無くても数値サマリは出る)。
"${PY}" -m pip install -q matplotlib

if [ "${WITH_TF:-0}" = "1" ]; then
    # 評価環境には tensorflow 2.13.0 が入っている。自作エージェントが import しないなら
    # 不要(約500MB・インストールに数分)なので既定では入れない。
    echo "--- installing tensorflow 2.13.0"
    "${PY}" -m pip install -q tensorflow==2.13.0
fi

if [ "${MODE}" = "train" ]; then
    echo "--- installing 学習用の追加依存"
    # handyrl/train.py が torch.utils.tensorboard を使う
    "${PY}" -m pip install -q tensorboard
fi

# protobuf について:
# 初級セミナー教材は protobuf 3系 + googleapis-common-protos==1.63.0 の組み合わせを
# 案内しているが、Phase2 の実行では protobuf 7.36.1 のまま ray が正常に動作した。
# したがってここでは protobuf を固定しない。ray が
# google.protobuf.runtime_version の ImportError で起動しない場合にのみ、
# 教材の案内どおり以下を試すこと:
#     pip install "googleapis-common-protos==1.63.0" "google-api-core==2.15.0"

# -----------------------------------------------------------------------------
# 4. 動作確認
# -----------------------------------------------------------------------------
echo "--- import check"
"${PY}" -c "import ASRCAISim1; print('ASRCAISim1 OK')"
"${PY}" -c "import torch; print('torch', torch.__version__)"
"${PY}" -c "import pandas; print('pandas', pandas.__version__)"
# 評価環境は torch 2.7.0 / pandas 2.1.4。ここがズレていたら学習をやり直すこと。
echo "--- nproc: $(nproc)   (評価環境は vCPU 4)"

cat <<EOF

=== setup 完了 ===
以後の実行は必ずこの Python を使うこと:
    ${PY}

対戦を1回だけ試す:
    cd ${REPO_DIR} && ${PY} validate.py --num-validation 1

ベースラインをまとめて測る(kaggle_nb/run_matches.py の説明を参照):
    cd ${REPO_DIR} && ${PY} kaggle_nb/run_matches.py \\
        --myagent-module-path tutorial/SimpleAgent --num 20 --jobs 4

EOF
