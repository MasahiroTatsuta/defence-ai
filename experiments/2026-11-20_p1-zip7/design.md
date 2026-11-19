# P1 実ZIP7 設計（2026-11-20、初回POST前に固定）

P1の[設計](../2026-11-19_p1-design/design.md) 3-5、[S1a実ZIP7](../2026-11-15_s1a-zip7/design.md)と同じ作法。前提：P1独立追試720の最終判定 `noninferior`（[結果](../2026-11-19_p1-confirmation/result.md)）。強さの測定ではない（得点は診断のみ、性能標本へ加算しない）。

## 1. 目的
**実際に提出するZIPそのもの**（`learnerr0_p1_v120_20261120_candidate.zip`、SHA 082d7788…b61d、4,560,350 bytes、17 flat）が、評価条件（v1.2.0・CPU・オフライン・行動3秒・メモリ7.5GiB）で探索・追試にない相手（H4・BenchMark・C0・自己対戦）にも最後まで動くことを確かめる。

## 2. 合否（事前固定、`analyze.py`）
すべて満たせば合格。1つでも欠ければ不合格で、原因を特定するまで提出用にしない。
1. Kaggle側でHostと同じ手順で作ったZIPのSHA・サイズが `actual_zip.json` と一致し、**そのZIPを展開した17ファイル**だけを自軍Agentにしたこと（全member SHA一致、flat、64MiB未満）。自己対戦の相手はその展開物の複製。
2. 7戦すべて完走し、error・TimeOut・MemoryLimit・例外が0。
3. 両陣営の全行動が3秒未満、生成＋初回行動が3秒未満、最大RSSが7.5GiB未満（`--time-out 3.0 --memory-limit 7.5` は不変）。
4. S1・P1検査が全戦合格：役の不一致0、K超過介入0、P1の差し替え規則の全行再計算（`verify_reference.check_match`）合格・P1記録の欠け0・評価の例外0、支援機turnの機体基準変換、自機MWS時はNN回避、保存入力からのNN行動の厳密再生。
5. 全出力の回収とHost独立検査に合格（Notebookのコード一致、非公開・Internet Off・GPUなし、v1.2.0 wheelのSHA一致）。

## 3. 中身
| 項目 | 内容 |
|---|---|
| 7条件 | H4赤/青、BenchMark赤/青、C0赤/青、自己対戦赤（R0・S1aの実ZIP7と同じ） |
| seed | 28126001〜007（P1のseed監査で予約済み、`p1_seed_binding.json` の actual_zip7。探索・追試と同じ binding、bytes一致） |
| job | `actual_ZIP_0`（1戦）→全回収・検査合格後に `actual_ZIP_1`（6戦）。再POSTは1回まで。期限 11/24 23:59 JST（`clock.json`） |
| Agent bytes | `p1_source.zip` は探索・追試の凍結とbytes一致（build時に照合）。提出用ZIPは P1_candidate.zip（SHA 67f4eea4…）の17memberを、R0・S1aの提出ZIPを1bitも違わず再現できる形式（無圧縮・名前順・固定時刻・flat）でまとめ直したもの |
| 計測器 | 探索・追試と同じhelpers ＋ C0相手の `c0_reference.py`（S1a実ZIP7と同一bytes） |
| 変更点 | Notebookの `project`（提出用ZIPの再現・展開）と `select_opponent`（H4/BenchMark/C0/自己対戦）、Hostの `verify.py`（7条件・ZIP結合票の照合、自己対戦は2module） |

手元の確認：`test_projection.py`（Notebookの展開部をHostで実行：再現ZIPが提出用ZIPと全bytes一致、展開物だけを使用、自己対戦の複製、SHA改変・別の腕・別段階・想定外の相手は拒否、7カードのNotebookがすべて構文解析可）、`test_analyze.py`（合否式の模擬：正常は合格、3秒・初回・RSS・別ZIP・欠損・役の不一致・P1評価の例外・P1記録の欠け・job失敗/欠落は拒否）、P1版の `s1_check` をS1a実ZIP7の実記録6戦（自己対戦8actorを含む）に当てて合格。

## 4. 合格後
- `python3 -B export.py`：`submissions/learnerr0_p1_v120_20261120_experimental.zip` とDesktopへ複製し `submissions/log.md` に記録。
- 提出2枠の案を出す：①S1a（公開実績あり）②P1（R0と入れ替え）。決めるのも投稿もユーザー。
