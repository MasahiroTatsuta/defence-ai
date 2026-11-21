# 9〜10月の生データの退避（2026-11-22、ユーザー指示）

ユーザー指示：「月ごとにzipにしてgitで管理する。できたら消す」（旧v1.1.0の配布ZIPも同じ扱い）。
中身の大半が圧縮済み（.gz・.pth・.zip）でZIPにしても縮まず、Git本体やGitHubの通常のpushには載らない大きさ（約14.4GiB）なので、
データは非公開リポジトリのGitHub Release（`archive-2026-09`、`archive-2026-10`）へ置き、Gitには台帳だけを置く（ユーザー選択）。

| 月 | 台帳 | ファイル | 大きさ | 分割 |
|---|---|---|---|---|
| 2026-09 | [manifest.json](2026-09/manifest.json) | 160 | 0.36GiB | 1 |
| 2026-10（旧v1.1.0の `zip_data` 3件と `pre-v1.1.0-5aeecd6/` を含む） | [manifest.json](2026-10/manifest.json) | 52,662 | 14.0GiB | 11 |

- 対象：`experiments/2026-09-*`・`2026-10-*` のGit対象外ファイル（無視・未追跡の両方）。Gitで管理しているファイル（結果・判断の文書など）は動かさない。
- 1.5GB超のファイル（10月の `runtime.tar.gz` 3.3GB）は、byte範囲の断片 `path.pieceNN` に分けて入れる。復元は断片を順に連結し、台帳の `whole_sha256` と照合する。
- 各分割は、作る→Releaseへ上げる→Releaseから取り直してZIPのSHAと全memberのSHA・大きさを台帳と照合（`verified_partNN.json`）→手元の元ファイルが台帳と同じSHAのときだけ消す、の順。手順は [tools/cold_archive.py](../../tools/cold_archive.py)。
- **seed：** 消したファイルに記録されていた設定seedの範囲は `archived_seed_index.json` に残す。以後のseed監査（`seed_audit.py` の写し）は名前にseedを含むJSONの `ranges` を読むので、このファイルを自動で読む。10月の338区間はすべてD2のseed監査（d2_seed_audit.json.gz）の既知範囲に含まれ、seedを持つ39,830ファイルは全部同じSHAでD2監査に読まれていたことを確認した。
- 復元：`gh release download archive-2026-10 --repo MasahiroTatsuta/defence-ai --pattern 'defence-ai_2026-10_part03.zip'` → リポジトリ直下で展開（断片は連結）。
- R1の学習データは11/14以降の記録だけを使うので、この退避の影響を受けない。
