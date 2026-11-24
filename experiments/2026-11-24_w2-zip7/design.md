# W2 実ZIP7 設計（2026-11-24、初回POST前に固定）

[D2実ZIP7](../2026-11-22_d2-zip7/design.md)・[W1実ZIP7](../2026-11-20_w1-zip7/design.md)と同じ作法・同じ合否。前提：W2独立追試720の最終判定 `noninferior`（[結果](../2026-11-23_w2-confirmation/result.md)）。強さの測定ではない（得点は診断のみ、性能標本へ加算しない）。

## 1. 目的
**実際に提出するZIPそのもの**（`learnerr0_w2_v120_20261124_candidate.zip`、`actual_zip.json`、21 flat）が、評価条件（v1.2.0・CPU・オフライン・行動3秒・メモリ7.5GiB）で探索・追試にない相手（H4・BenchMark・C0・自己対戦）にも最後まで動くことを確かめる。

## 2. 合否（事前固定、`analyze.py`）
D2実ZIP7の2章と同じ条件にW2を足したもの：役の不一致0、K超過介入0、D2の担当とW1の弾温存とW2の支援機の弾温存の全行再計算（`w2_verify.check_match(·,'W2')`）合格・担当/W1/W2の記録の欠け0・評価の例外0、N1の記録0（旗off）、支援機turnの機体基準変換、自機MWS時はNN回避、NN行動の厳密再生。加えて全7戦error 0、1手の最大・生成＋初回とも3秒未満、最大RSS 7.5GiB未満。

## 3. 中身
| 項目 | 内容 |
|---|---|
| 7条件 | H4赤/青、BenchMark赤/青、C0赤/青、自己対戦赤 |
| seed | 28166001〜007（W2のseed監査で予約済み、`w2_seed_binding.json` の actual_zip7、探索・追試と同じ binding） |
| job | `actual_ZIP_0`（1戦）→全回収・検査合格後に `actual_ZIP_1`（6戦）。再POSTは1回まで。期限 11/27 23:59 JST |
| Agent bytes | `w2_source.zip` は探索・追試の凍結とbytes一致（build時に照合）。提出用ZIPは W2D_candidate.zip（SHA a1c841d3…）の21memberを、R0・S1a・P1・W1・D2の提出ZIPを1bitも違わず再現できる形式でまとめ直したもの（SHA dd6683f4…、4,583,799bytes）。D2の提出ZIPとの差は `s1_adapter.py`・`s1_arm.py`（変更）と `n1_reference.py`（旗offのN1、探索・追試と同じbytes）・`w2_reference.py`（追加）だけ |
| 計測器 | 探索・追試と同じhelpers ＋ `c0_reference.py`（D2実ZIP7と同一bytes） |

手元の確認：`test_projection.py`（再現ZIPが提出用ZIPと全bytes一致・候補ZIPと全member一致、展開物だけを使用、自己対戦の複製、SHA改変・別の腕・別段階・想定外の相手は拒否、Notebook構文）、`test_analyze.py`（合否式の模擬：3秒・初回・RSS・別ZIP・欠損・役の不一致・担当/W1/W2評価の例外・記録の欠け・N1の記録・job失敗/欠落は拒否）。

## 4. 合格後
- `python3 -B export.py`：`submissions/learnerr0_w2_v120_20261124_experimental.zip` とDesktopへ複製し `submissions/log.md` に記録。
- 公開比較・提出枠の候補として出す（決定・投稿はユーザー）。W2は公開の長い試合での弾切れを狙う案で、手元の得点の改善は小さいので、効果は公開比較で見る。
