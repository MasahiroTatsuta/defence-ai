"""接続・回収のstdlib共通部。秘匿値を保存しない。"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OWNER = 'masahirotatsuta'


def read(path):
    return json.loads(Path(path).read_bytes())


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.saving')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    temporary.replace(path)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def stamp():
    return datetime.now(timezone.utc).isoformat()


def verified_tls():
    # このMacの標準PythonのCA不足を、既存certifiの検証済みCAで補う。
    # 証明書検証を無効化しない。Kaggle側には不要。
    if not os.environ.get('SSL_CERT_FILE'):
        try:
            import certifi
        except ImportError:
            return
        os.environ['SSL_CERT_FILE'] = certifi.where()


# 2026-11-14: Kaggle APIが既定のPython-urllib User-Agentへ404を返すようになったため、
# 同一プロセスの全urlopenへ明示的なUser-Agentを付ける（認証・検証・再送の挙動は不変）。
import urllib.request as _request
_opener = _request.build_opener()
_opener.addheaders = [('User-Agent', 'defence-ai-client/1.0')]
_request.install_opener(_opener)
