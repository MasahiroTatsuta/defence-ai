# S1a 実ZIP7 設計（2026-11-15、初回POST前に固定）

作成：Claude Code / Fable 5.2。この文書・`analyze.py`・カード・ZIPのSHAは初回POST前にコミットし、`release.json`で固定する。

## 1. 目的

[独立追試360](../2026-11-15_s1-confirmation/result.md)で経路Aを通過したS1aについて、**実際に提出するZIPそのもの**が評価条件（v1.2.0・CPU・オフライン・行動3秒・メモリ7.5GiB）で最後まで動くことを確認する。強さの測定ではない（得点は診断のみ、性能標本へ加算しない）。

## 2. 合否（事前固定）

次をすべて満たせば合格。1つでも欠ければ不合格で、原因を特定するまで提出用にしない。

1. Kaggle側でHostと同じ手順で作ったZIPのSHA・サイズが `actual_zip.json` と一致し、**そのZIPを展開した16ファイル**だけをAgentとして使っていること（全memberのSHA一致、flat、64MiB未満）。
2. 7戦すべて完走し、error・TimeOut・MemoryLimit・例外が0。
3. 両陣営の全行動が3秒未満、生成＋初回行動が3秒未満、最大RSSが7.5GiB未満（`validate.py`相当の `--time-out 3.0 --memory-limit 7.5` は不変）。
4. S1検査が全戦合格：役の不一致0、K超過介入0、turnのみ差替え、自機MWS時はNN回避、保存入力からのNN行動の厳密再生。
5. 全出力の回収とHost独立検査に合格（Notebookのコード一致、非公開・Internet Off・GPUなし、v1.2.0 wheelのSHA一致）。

## 3. R0の実ZIP7（11/12）との対応

| 項目 | R0（11/12） | 今回S1a |
|---|---|---|
| 7条件 | H4赤/青、BenchMark赤/青、C0赤/青、自己対戦赤 | 同じ |
| seed | カードごとに別の新seed | 同じ形。新seed 28086001〜28086007（全保持ファイルを監査して予約） |
| job | 先頭1戦→全回収・検査後に残り6戦 | 同じ |
| 制限 | 3秒 / 7.5GiB / CPU4 / オフライン | 同じ |
| ZIPの扱い | 選択がR0だったためInput上のR0をSHA照合して使用 | **提出用ZIPのbytesをKaggle側で再現→SHA一致→そのZIPを展開して使用**（R0より厳しい） |
| 計測 | 入出力の記録＋厳密再生 | 同じ（探索・追試と同一の計測器。modeはnormal） |

- 提出用ZIPは、探索・追試で使ったS1aの16ファイル（member SHAは `2026-11-14_s1-source/candidate_manifest.json` と一致）を、**R0提出ZIPと同じ形式**（無圧縮・名前順・固定時刻・flat）でまとめ直したもの。同じ手順でR0提出ZIPが1bitも違わず再現できることを確認済み。圧縮形式（deflate）は環境でbytesが変わりうるため使わない。中身のファイルは探索・追試と同一bytes。
- H4・BenchMark・C0・自己対戦は、S1では今回が初めて（探索・追試はB26/A25のみ）。汎用の計測器はG1 native（同じ4種の相手で合格）と同一bytes。
- 変更点はNotebookの展開部（ZIP再現とSHA確認の追加）とHostの `verify.py`（ZIP結合票の照合）だけ。手元で、Notebookの展開部の模擬実行（HostのZIPと全bytes一致、改変memberは拒否）と、追試原票を加工した検査器の模擬（正常は合格、SHA違い・サイズ違い・票欠落は拒否）を確認した。

## 4. 実行と合格後

- 2job（1戦＋6戦）、所要40〜60分の見込み。再POSTは1回まで。期限2026-11-19 23:59 JST。GPU0、競技投稿0。
- 計測器側の不具合で止まった場合は、Agent・ZIP・seed・制限を変えずに計測器だけ直して同条件で再実行する（Agent側の失敗は不合格として扱う）。
- 合格後：`python3 -B export.py` でZIPを `submissions/learnerr0_s1a_v120_20261115_experimental.zip` とDesktopへ複製し `submissions/log.md` に記録。
- **合格しても最終提出の選択はR0のまま。** 公開枠でR0と同時に投稿して比べ（投稿はユーザー操作）、下回らなければ切り替える。
