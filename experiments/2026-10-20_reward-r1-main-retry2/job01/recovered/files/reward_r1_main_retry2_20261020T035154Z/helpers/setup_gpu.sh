#!/usr/bin/env bash
set -euo pipefail
# 引数はこのNotebookが新規所有するvenvと、SHA検査済み配布ディレクトリのみ。
pool_venv="$1"
pool_dist="$2"
pool_constraints="$3"
test -x /usr/bin/python3.10
test ! -e "$pool_venv"
python3 -m pip install -q virtualenv==20.34.0
python3 -m virtualenv -q -p /usr/bin/python3.10 "$pool_venv"
pool_python="$pool_venv/bin/python"
"$pool_python" -m pip install -q --upgrade pip
# TFの依存を一度正規に揃え、その後に実L50と同じ既知のNumPy/typing版へ固定する。
"$pool_python" -m pip install -q tensorflow==2.13.0
(
    cd "$pool_dist"
    "$pool_python" -m pip install -q -c "$pool_constraints" -r requirements.txt \
        torch==2.7.0 numpy==1.26.4 typing-extensions==4.15.0 protobuf==4.25.8 \
        pandas==2.1.4 scikit-learn==1.6.1 lightgbm==4.5.0 timeout-decorator==0.5.0 \
        opencv-python-headless==4.11.0.86 tensorboard==2.13.0 psutil==7.0.0 matplotlib pyyaml
    "$pool_python" -m pip install -q --force-reinstall --no-deps ./*.whl
)
"$pool_python" -m pip freeze
