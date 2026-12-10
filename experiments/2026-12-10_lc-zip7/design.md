# LC 実ZIP7 設計（2026-12-10、初回POST前に固定）

[L2実ZIP7](../2026-11-28_l2-zip7/design.md)・[G2H実ZIP7](../2026-12-04_g2h-zip7/design.md)と同じ作法・同じ合否。前提：LC探索660 `superior`（M +.068）・LC独立追試880 `superior`（M +.0505）、最終 `superior`（[追試の結果](../2026-12-09_lc-confirmation/result.md)）。強さの測定ではない（得点は診断のみ、性能標本へ加算しない）。

## 1. 目的
**実際に提出するZIPそのもの**（`learnerr0_lc_v120_20261210_candidate.zip`、`actual_zip.json`、33 flat、SHA 27f0919d…c525、4,677,309 bytes）が、評価条件（v1.2.0・CPU・オフライン・行動3秒・メモリ7.5GiB）で、探索・追試にない相手（H4・BenchMark・C0・自己対戦）にも最後まで動くことを確かめる。

## 2. 合否（事前固定、`analyze.py`）
- 役の不一致0、K超過介入0、自機MWS時はNN回避、NN行動の厳密再生。
- 全規則の全行再計算に合格（LC追試と同じ `verify.rule_checks`）：D2の担当・W1・W2・Q1・守り役（切り替え630秒、それより前の差し替え0）・E2・PD・RC（評価の例外0、PD・RC は全行で NN の入力と照合）・EVF の control の行の全行再計算。
- 自軍は Kaggle 側で同じ手順で作り直した提出用ZIP（SHA一致）の展開物だけ（`actual_ZIP_binding.json`）。自己対戦の相手も同じ展開物の複製（全member のSHA）。
- 全7戦 error 0、1手の最大・生成＋初回ともに3秒未満、最大RSS 7.5GiB未満。

## 3. 中身
| 項目 | 内容 |
|---|---|
| 7条件 | H4赤/青、BenchMark赤/青、C0赤/青、自己対戦赤 |
| seed | 28336001〜007（LC の seed 監査で予約済み、`lc_seed_binding.json` の actual_zip7。探索・追試と同じ binding） |
| job | `actual_ZIP_0`（1戦）→ 全回収・Host独立検査に合格したら `actual_ZIP_1`（6戦）。再POSTは1回まで。期限 12/14 23:59 JST |
| Agent bytes | `lc_source.zip`・`lc_opponents.json`・seed binding は探索・追試の凍結と bytes一致（build時に照合）。提出用ZIPは LC_candidate.zip（SHA f3b6b17a…）の33memberを、S1a〜G2Hの提出ZIPを1bitも違わず再現できる形式でまとめ直したもの。L2の提出ZIPとの差は12ファイル（`package_actual.py` の DIFFERS） |
| 計測器 | LC追試と同じ helpers ＋ `c0_reference.py`（S3・G2H実ZIP7と同一bytes）を `lc_helpers.zip` に固める |
| 起動 | LC追試の launch.py（slot_gate・一覧と入力の確認のやり直し）で slug 接頭辞 `defence-ai-lcz`、lock `controller_lc.lock`（追試4本・HG が譲る） |

手元の確認：
- `test_projection.py`（→ `local_checks.json`）：Notebook 2つの構文、L2の提出ZIPの作り直し、Kaggle側の提出用ZIPの作り直しがHostのZIPと全bytes一致・その展開物だけを使用、候補ZIPと全member一致、自己対戦の複製、H4・BenchMark・C0 は projection。別の腕・別段階・想定外の相手・ZIPのSHA改変は拒否（10項目）。
- `test_analyze.py`：LC追試の受理記録の検査結果を使った模擬で合格、3秒・初回・RSS・別ZIP・展開物でない・検査の失敗・役の不一致・K超過・各因子の集計の欠け・630秒より前の差し替え・job欠落・カードの並び・未検査jobは拒否（17項目）。
- `test_slot_gate.py`・`test_launch_retry.py`：この dir の launch.py の bytes で合格。
- 未確認：Host の `verify_case` は ZIP7 の実データでしか通せない（H4・BenchMark・C0 の相手と自己対戦の記録が手元に無い）。先頭 job（H4赤1戦）の全回収・Host独立検査がその確認になる。自己対戦（両陣営とも LC）の規則の全行再計算は、検査器が機体の名前ごとに状態を持つことをコードで確かめた（実データは job 1 で初めて通る）。

## 4. 合格後
- `python3 -B export.py`：`submissions/learnerr0_lc_v120_20261210_experimental.zip` とDesktopへ複製し `submissions/log.md` に記録。
- 公開比較・提出枠の候補として出す（決定・投稿はユーザー）。いまの公開2枠は ①L2 ②Q1。
