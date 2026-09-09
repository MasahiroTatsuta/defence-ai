#!/usr/bin/env python
"""Kaggle Notebook のソースと出力ファイルを取得する。

公式の `kaggle` CLI は使わない。Kaggle が発行する新形式トークン(`KGAT_` で始まる)は
`Authorization: Bearer` 専用だが、CLI(最新の 1.7.4.5 時点)は `username:key` の
HTTP Basic 認証しか実装しておらず、新形式トークンでは 401 になるため。
ここでは REST API を Bearer で直接叩く。

トークンの置き場所(どちらでもよい):
    ~/.kaggle/kaggle.json の "key"     … {"username": "...", "key": "KGAT_..."}
    環境変数 KAGGLE_KEY

使い方:
    # 何が取れるか一覧するだけ(ダウンロードしない)
    python kaggle_nb/fetch_kernel.py --list

    # 既定のフィルタで取得(学習ログ・レーティング履歴・notebook・stdout)
    python kaggle_nb/fetch_kernel.py --out /tmp/kaggle_out

    # パターンを指定して取得
    python kaggle_nb/fetch_kernel.py --out /tmp/kaggle_out --include 'matches/.*\\.csv$'
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

API = 'https://www.kaggle.com/api/v1'

# 既定で取ってくるもの。リポジトリのクローンごと出力に含まれるため、
# 明示的に絞らないと .git や whl まで落ちてくる。
DEFAULT_INCLUDE = [
    r'/matches/matches_.*\.csv$',        # 全対戦結果(レーティング履歴の本体)
    r'/matches/checkpoints/.*\.dat$',    # MatchMaker の状態スナップショット
    r'/logs/.*/events\.out\.tfevents\.', # TensorBoard
    r'/policies/checkpoints/.*\.pth$',   # 学習済み重み
]
# include に一致しても、こちらに一致したら除外する。
DEFAULT_EXCLUDE = [
    r'/\.git/',
    r'/policies/weight_pool/',           # 過去方策のプール。数が多く再現もできるので不要
    r'/__pycache__/',
]


def token():
    t = os.environ.get('KAGGLE_KEY')
    if t:
        return t
    path = os.path.expanduser('~/.kaggle/kaggle.json')
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f).get('key')
    sys.exit('ERROR: トークンが見つかりません。~/.kaggle/kaggle.json か KAGGLE_KEY に置いてください。')


def get(url, tok, binary=False):
    req = urllib.request.Request(url, headers={'Authorization': f'Bearer {tok}'})
    with urllib.request.urlopen(req) as r:
        data = r.read()
    return data if binary else json.loads(data)


def fetch_files(user, slug, tok, cache=None):
    """kernels/output をページングしながら全ファイル分のエントリを集める。

    出力には git clone したリポジトリが丸ごと含まれるため件数が非常に多く
    (Phase2 の実行では 65,874 件)、1ページ 500 件・毎回 log(数百KB)が付いてくる
    仕様のため一覧の取得だけで数分かかる。`cache` を渡すと結果を保存し、
    次回はそれを再利用する。**ファイルの url は署名付きで有効期限があるので、
    ダウンロードに失敗するようになったらキャッシュを消して取り直すこと。**
    """
    if cache and os.path.exists(cache):
        with open(cache, encoding='utf-8') as f:
            c = json.load(f)
        print(f'  (キャッシュ {cache} から {len(c["files"])} 件)', file=sys.stderr)
        return c['files'], c.get('log')

    files, page, log = [], None, None
    while True:
        q = {'user_name': user, 'kernel_slug': slug}
        if page:
            q['page_token'] = page
        r = get(f'{API}/kernels/output?' + urllib.parse.urlencode(q), tok)
        if log is None:
            log = r.get('log') or r.get('logNullable')
        files.extend(r.get('files') or [])
        page = r.get('nextPageToken') or r.get('nextPageTokenNullable')
        print(f'  ... {len(files)} 件', file=sys.stderr)
        if not page:
            break
    if cache:
        os.makedirs(os.path.dirname(os.path.abspath(cache)), exist_ok=True)
        with open(cache, 'w', encoding='utf-8') as f:
            json.dump({'files': files, 'log': log}, f)
        print(f'  (キャッシュを {cache} に保存)', file=sys.stderr)
    return files, log


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--user', default='masahirotatsuta')
    ap.add_argument('--slug', default='defence-ai')
    ap.add_argument('--out', default='/tmp/kaggle_out')
    ap.add_argument('--include', action='append', default=None,
                    help='取得するファイル名の正規表現。複数指定可。既定は学習ログ一式')
    ap.add_argument('--exclude', action='append', default=None)
    ap.add_argument('--list', action='store_true',
                    help='ダウンロードせずファイル名だけ表示する')
    ap.add_argument('--cache', default=None,
                    help='ファイル一覧のキャッシュ。一覧取得は数分かかるので再実行時に指定する')
    args = ap.parse_args()

    tok = token()
    inc = [re.compile(p) for p in (args.include or DEFAULT_INCLUDE)]
    exc = [re.compile(p) for p in (args.exclude or DEFAULT_EXCLUDE)]

    print(f'=== {args.user}/{args.slug} ===', file=sys.stderr)

    # --- notebook 本体とメタデータ ---
    pull = get(f'{API}/kernels/pull?'
               + urllib.parse.urlencode({'user_name': args.user, 'kernel_slug': args.slug}), tok)
    meta, blob = pull['metadata'], pull['blob']

    # --- 出力ファイルの一覧(ページング) ---
    print('ファイル一覧を取得中', file=sys.stderr)
    files, log = fetch_files(args.user, args.slug, tok, args.cache)

    def wanted(name):
        return any(p.search(name) for p in inc) and not any(p.search(name) for p in exc)

    targets = [f for f in files if wanted(f.get('fileName') or f.get('fileNameNullable') or '')]

    print(f'\n出力ファイル {len(files)} 件中、対象 {len(targets)} 件', file=sys.stderr)
    for f in targets:
        print('  ' + (f.get('fileName') or f.get('fileNameNullable')))
    if args.list:
        return

    os.makedirs(args.out, exist_ok=True)

    ext = '.ipynb' if blob.get('kernelType') == 'notebook' else '.py'
    nb_path = os.path.join(args.out, blob.get('slug', args.slug) + ext)
    with open(nb_path, 'w', encoding='utf-8') as f:
        f.write(blob['source'])
    print(f'\n[saved] {nb_path}', file=sys.stderr)

    meta_path = os.path.join(args.out, 'kernel-metadata.json')
    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(f'[saved] {meta_path}', file=sys.stderr)

    if log:
        log_path = os.path.join(args.out, 'kernel-log.json')
        with open(log_path, 'w', encoding='utf-8') as f:
            f.write(log)
        # 読みやすいプレーンテキスト版も出す
        try:
            entries = json.loads(log)
            txt_path = os.path.join(args.out, 'kernel-log.txt')
            with open(txt_path, 'w', encoding='utf-8') as f:
                for e in entries:
                    f.write(e.get('data', ''))
            print(f'[saved] {log_path}\n[saved] {txt_path}', file=sys.stderr)
        except Exception:
            print(f'[saved] {log_path} (テキスト化はスキップ)', file=sys.stderr)

    for f in targets:
        name = f.get('fileName') or f.get('fileNameNullable')
        url = f.get('url') or f.get('urlNullable')
        dst = os.path.join(args.out, 'files', name)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        # url は署名付きの kaggleusercontent なので Bearer は付けない
        with urllib.request.urlopen(url) as r, open(dst, 'wb') as w:
            w.write(r.read())
        print(f'[saved] {dst} ({os.path.getsize(dst)} bytes)', file=sys.stderr)


if __name__ == '__main__':
    main()
