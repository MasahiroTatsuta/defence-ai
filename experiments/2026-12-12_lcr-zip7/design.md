# LCR 実ZIP7 設計（2026-12-12、初回POST前に固定）

[LC実ZIP7](../2026-12-10_lc-zip7/design.md)と同じ作法・同じ合否。前提：LCR探索660 `noninferior`（M +.0139）・LCR独立追試880 `noninferior`（M +.0133、速攻型 62→86勝/160）、最終 `noninferior`（[追試の結果](../2026-12-12_lcr-confirmation/result.md)）。強さの測定ではない（得点は診断のみ、性能標本へ加算しない）。

## 1. 目的
**実際に提出するZIPそのもの**（`learnerr0_lcr_v120_20261212_candidate.zip`、`actual_zip.json`、35 flat）が、評価条件（v1.2.0・CPU・オフライン・行動3秒・メモリ7.5GiB）で、探索・追試にない相手（H4・BenchMark・C0・自己対戦）にも最後まで動くことを確かめる。

## 2. 合否（事前固定、`analyze.py`）
- 役の不一致0、K超過介入0、自機MWS時はNN回避、NN行動の厳密再生。
- 全規則の全行再計算に合格（LCR追試と同じ `verify.rule_checks`）：D2の担当・W1・W2・Q1・守り役（切り替え630秒。HG が働いた行は hg_verify が戻してから渡す）・E2・PD・RC（評価の例外0、PD・RC は全行で NN の入力と照合）・HG（機体ごとの引き金の再計算）・HR（gate・突破役の高度保持・護衛の距離の上限の全行再計算）・EVF の control の行の全行再計算。
- 自軍は Kaggle 側で同じ手順で作り直した提出用ZIP（SHA一致）の展開物だけ（`actual_ZIP_binding.json`）。自己対戦の相手も同じ展開物の複製（全member のSHA）。
- 全7戦 error 0、1手の最大・生成＋初回ともに3秒未満、最大RSS 7.5GiB未満。
- HG・HR が働くかどうかは合否に使わない（H4・BenchMark・C0 は速攻型ではないので、働かないのが普通）。働いた場合も全行の再計算が合っていることを求める。

## 3. 中身
| 項目 | 内容 |
|---|---|
| 7条件 | H4赤/青、BenchMark赤/青、C0赤/青、自己対戦赤 |
| seed | 28376001〜007（LCR の seed 監査で予約済み、`lcr_seed_binding.json` の actual_zip7。探索・追試と同じ binding） |
| job | `actual_ZIP_0`（1戦）→ 全回収・Host独立検査に合格したら `actual_ZIP_1`（6戦）。再POSTは1回まで。期限 12/16 23:59 JST |
| Agent bytes | `lcr_source.zip`・`lcr_opponents.json`・seed binding は探索・追試の凍結と bytes一致（build時に照合）。提出用ZIPは LCR_candidate.zip（SHA 9f3a7b08…）の35memberを、S1a〜LCの提出ZIPを1bitも違わず再現できる形式でまとめ直したもの。LC の提出ZIPとの差は4ファイル（`hg_reference.py`・`hr_reference.py` を追加、`s1_adapter.py`・`s1_arm.py` を変更。`package_actual.py` の DIFFERS） |
| 計測器 | LCR追試と同じ helpers ＋ `c0_reference.py`（LC実ZIP7と同一bytes）を `lcr_helpers.zip` に固める |
| 起動 | LCR追試の launch.py（slot_gate・一覧と入力の確認のやり直し）で slug 接頭辞 `defence-ai-lrz`、lock `controller_lc.lock` |

手元の確認：
- `test_projection.py`（→ `local_checks.json`）：Notebook 2つの構文、LCの提出ZIPの作り直し、Kaggle側の提出用ZIPの作り直しがHostのZIPと全bytes一致・その展開物だけを使用、候補ZIPと全member一致、自己対戦の複製、H4・BenchMark・C0 は projection。別の腕・別段階・想定外の相手・ZIPのSHA改変は拒否。
- `test_analyze.py`：LCR追試の受理記録の検査結果を使った模擬で合格、3秒・初回・RSS・別ZIP・展開物でない・検査の失敗・役の不一致・K超過・各因子（HG・HR を含む）の集計の欠けや矛盾・630秒より前の差し替え・job欠落・カードの並び・未検査jobは拒否。
- `test_slot_gate.py`・`test_launch_retry.py`：この dir の launch.py の bytes で合格。
- 未確認：Host の `verify_case` は ZIP7 の実データでしか通せない（H4・BenchMark・C0 の相手と自己対戦の記録が手元に無い）。先頭 job（H4赤1戦）の全回収・Host独立検査がその確認になる。自己対戦（両陣営とも LCR）の規則の全行再計算は、HG の再計算（`hg_verify.replay`）と各検査器が機体の名前ごとに状態を持つことをコードで確かめた（実データは job 1 で初めて通る）。

## 4. 合格後
- `python3 -B export.py`：`submissions/learnerr0_lcr_v120_20261212_experimental.zip` とDesktopへ複製し `submissions/log.md` に記録。
- 最終の判定は `noninferior` なので、LC から替えるかは公開比較（例：①LC ②LCR、または ①L2 ②LCR）を見てユーザーと決める（投稿はユーザー）。いまの公開2枠は ①L2 ②LC。
