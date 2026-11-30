# Q2 実ZIP7 設計（2026-12-01、初回POST前に固定）

[E1実ZIP7](../2026-11-29_e1-zip7/design.md)・[Q1実ZIP7](../2026-11-25_q1-zip7/design.md)と同じ作法・同じ合否。前提：Q2独立追試720の最終判定 `noninferior`（[結果](../2026-11-30_q2-confirmation/result.md)、探索・追試とも `noninferior`）。強さの測定ではない（得点は診断のみ、性能標本へ加算しない）。

## 1. 目的
**実際に提出するZIPそのもの**（`learnerr0_q2_v120_20261130_candidate.zip`、`actual_zip.json`、26 flat）が、評価条件（v1.2.0・CPU・オフライン・行動3秒・メモリ7.5GiB）で探索・追試にない相手（H4・BenchMark・C0・自己対戦）にも最後まで動くことを確かめる。

## 2. 合否（事前固定、`analyze.py`）
E1実ZIP7の2章と同じ条件にQ2を足したもの：役の不一致0、K超過介入0、D2の担当・W1の弾温存・W2の支援機の弾温存・Q1の接近速度の規律・E1の相手護衛への40km超の射撃の禁止・Q2の突破役の接近速度の規律・630秒以降の守り役のturnの全行再計算（`q2_verify.check_match(·,'Q2')`。内部でE1の記録へ戻して `e1_verify` も通す）合格・各記録の欠け0・評価の例外0、630秒より前のL2差し替え0、N1の記録0（旗off）、支援機turnの機体基準変換、自機MWS時はNN回避、NN行動の厳密再生。加えて全7戦error 0、1手の最大・生成＋初回とも3秒未満、最大RSS 7.5GiB未満。

## 3. 中身
| 項目 | 内容 |
|---|---|
| 7条件 | H4赤/青、BenchMark赤/青、C0赤/青、自己対戦赤 |
| seed | 28216001〜007（Q2のseed監査で予約済み、`q2_seed_binding.json` の actual_zip7、探索・追試と同じ binding） |
| job | `actual_ZIP_0`（1戦）→全回収・検査合格後に `actual_ZIP_1`（6戦）。再POSTは1回まで。期限 12/06 23:59 JST |
| Agent bytes | `q2_source.zip` は探索・追試の凍結とbytes一致（build時に照合）。提出用ZIPは Q2_candidate.zip（SHA abca4d29…）の26memberを、R0・S1a・P1・W1・D2・W2・Q1・L2・E1の提出ZIPを1bitも違わず再現できる形式でまとめ直したもの（SHA adb786d8…1c36、4,612,191bytes）。E1の提出ZIPとの差は `s1_adapter.py`・`s1_arm.py`（変更）と `q2_reference.py`（追加）だけ |
| 計測器 | 探索・追試と同じhelpers ＋ `c0_reference.py`（E1実ZIP7と同一bytes） |

手元の確認：`test_projection.py`（再現ZIPが提出用ZIPと全bytes一致・候補ZIPと全member一致、展開物だけを使用、自己対戦の複製、SHA改変・別の腕・別段階・想定外の相手は拒否、Notebook構文）、`test_analyze.py`（合否式の模擬：3秒・初回・RSS・別ZIP・欠損・役の不一致・担当/W1/W2/Q1/L2/E1/Q2評価の例外・記録の欠け・630秒より前の差し替え・N1の記録・job失敗/欠落は拒否、24項目）。

## 4. 合格後
- `python3 -B export.py`：`submissions/learnerr0_q2_v120_20261130_experimental.zip` とDesktopへ複製し `submissions/log.md` に記録。
- 公開比較・提出枠の候補として出す（決定・投稿はユーザー）。いまの公開2枠は①E1 ②Q1。
