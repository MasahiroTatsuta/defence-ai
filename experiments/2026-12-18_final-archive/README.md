# 凍結時の全退避（2026-12-18）

ユーザー指定「それ以外のデータは github にバックアップ取った後このPCから全て削除」により、プロジェクト凍結時に手元にあった
**Git 管理外のファイル全部**（`git ls-files --others` の ignored／untracked。`.venv/` は作り直せるので除く）を、
1.5GB 以下の ZIP に分けて非公開 GitHub Release **`final-2026-12-18`** へ上げた。道具は [tools/final_archive.py](../../tools/final_archive.py)。

| ファイル | 中身 |
|---|---|
| `ledger.jsonl.gz` | 1行1ファイルの台帳：`path`（リポジトリ直下からの相対）・`size`・`sha256`・`mtime`・`part` |
| `plan.json` | ファイル数・合計 bytes・分割数・台帳の SHA256 |
| `verified/partNN.json` | 分割ごとの合格票：ZIP の SHA256・bytes と、GitHub 側の asset digest（sha256）が一致したこと |

検査：build のとき各ファイルを読みながら SHA256 を取り直して台帳と比べ、ZIP を閉じた後に CRC を検査（testzip）。
上げた後、GitHub の asset の大きさと digest が手元の ZIP と一致したものだけを合格にした。全分割の合格を確かめてから、手元の作業フォルダを削除した。

## 復元

```bash
git clone git@github.com:MasahiroTatsuta/defence-ai.git ~/dev/defence-ai && cd ~/dev/defence-ai
gh release download final-2026-12-18 -R MasahiroTatsuta/defence-ai -p 'defence-ai-final-part01.zip' -D /tmp/restore   # 必要な分割だけ
unzip -o /tmp/restore/defence-ai-final-part01.zip -d .
```

どのファイルがどの分割にあるかは台帳で引く：
`python3 -c "import gzip,json;[print(r['part'],r['path']) for r in map(json.loads,gzip.open('experiments/2026-12-18_final-archive/ledger.jsonl.gz','rt')) if 'submissions/' in r['path']]"`

それより前に退避したもの（`archive-2026-09`・`archive-2026-10`・`runs-2026-11-24`・`runs-2026-11-26`・`runs-2026-12-09`・`r1-data-v1`）は、それぞれの台帳 dir を見る。
