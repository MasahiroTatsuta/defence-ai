# W1 実ZIP7 設計（2026-11-21、初回POST前に固定）

[P1実ZIP7](../2026-11-20_p1-zip7/design.md)と同じ作法・同じ合否。前提：W1独立追試720の最終判定 `noninferior`（[結果](../2026-11-20_w1-confirmation/result.md)）。強さの測定ではない（得点は診断のみ、性能標本へ加算しない）。

## 1. 目的
**実際に提出するZIPそのもの**（`learnerr0_w1_v120_20261121_candidate.zip`、SHA 54d7eebd…6679、4,565,467 bytes、18 flat）が、評価条件（v1.2.0・CPU・オフライン・行動3秒・メモリ7.5GiB）で探索・追試にない相手（H4・BenchMark・C0・自己対戦）にも最後まで動くことを確かめる。

## 2. 合否（事前固定、`analyze.py`）
P1実ZIP7の2章と同じ5条件。4はW1の規則を加える：役の不一致0、K超過介入0、P1とW1の差し替え規則の全行再計算（`w1_verify.check_match`）合格・P1/W1記録の欠け0・評価の例外0、支援機turnの機体基準変換、自機MWS時はNN回避、NN行動の厳密再生。

## 3. 中身
| 項目 | 内容 |
|---|---|
| 7条件 | H4赤/青、BenchMark赤/青、C0赤/青、自己対戦赤 |
| seed | 28136001〜007（W1のseed監査で予約済み、`w1_seed_binding.json` の actual_zip7、探索・追試と同じ binding） |
| job | `actual_ZIP_0`（1戦）→全回収・検査合格後に `actual_ZIP_1`（6戦）。再POSTは1回まで。期限 11/25 23:59 JST |
| Agent bytes | `w1_source.zip` は探索・追試の凍結とbytes一致（build時に照合）。提出用ZIPは W1_candidate.zip（SHA 5fbdaa73…）の18memberを、R0・S1a・P1の提出ZIPを1bitも違わず再現できる形式でまとめ直したもの |
| 計測器 | 探索・追試と同じhelpers ＋ `c0_reference.py` |

手元の確認：`test_projection.py`（再現ZIPが提出用ZIPと全bytes一致、展開物だけを使用、自己対戦の複製、SHA改変・別の腕・別段階・想定外の相手は拒否、Notebook構文）、`test_analyze.py`（合否式の模擬：3秒・初回・RSS・別ZIP・欠損・役の不一致・P1/W1評価の例外・記録の欠け・job失敗/欠落は拒否）、W1版の `s1_check` をP1実ZIP7の実記録7戦（自己対戦8actorを含む）に当てて合格。

## 4. 合格後
- `python3 -B export.py`：`submissions/learnerr0_w1_v120_20261121_experimental.zip` とDesktopへ複製し `submissions/log.md` に記録。
- 提出枠②をP1からW1に替える案を出す（決定・投稿はユーザー）。
