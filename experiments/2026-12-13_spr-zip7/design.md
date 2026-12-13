# SPR 実ZIP7 設計（2026-12-13、初回POST前に固定）

[LCD実ZIP7](../2026-12-13_lcd-zip7/design.md)と同じ作法・同じ合否で、候補を SPR（[設計](../2026-12-13_spr-design/design.md)）に替えたもの。強さの測定ではない（得点は診断のみ、性能標本へ加算しない）。
前提（前段の関門）：**SPR の試験の先頭jobが全回収・Host独立検査に合格したこと**（`experiments/2026-12-13_spr-screen/accepted/exploration_0.json` の status が `all_raw_independently_verified`。先頭jobの関門には SPR の仕組みの確認と4因子のしきい値を含む）。
SPR は大きく狙う案で、ユーザーの方針（12/13「試験は飛ばして提出してしまいます」）により、性能の判定（試験の verdict）は待たない。提出するかはユーザーが決める。

## 1. 目的
**実際に提出するZIPそのもの**（`learnerr0_spr_v120_20261213_candidate.zip`、`actual_zip.json`、36 flat）が、評価条件（v1.2.0・CPU・オフライン・行動3秒・メモリ7.5GiB）で、試験にない相手（H4・BenchMark・C0・自己対戦）にも最後まで動くことを確かめる。

## 2. 合否（事前固定、`analyze.py`）
- 役の不一致0、K超過介入0、自機MWS時はNN回避、NN行動の厳密再生。
- 全規則の全行再計算に合格（SPR の試験と同じ `verify.rule_checks`：`spr_verify` が SPR の記録を全行で再計算し、SPR を戻した行を LCD と同じ連鎖〈RC → PD → HR（遅れ）→ E2 → HG → L2〉と EVF の control の行の検査へ）。
- 自軍は Kaggle 側で同じ手順で作り直した提出用ZIP（SHA一致）の展開物だけ（`actual_ZIP_binding.json`）。自己対戦の相手も同じ展開物の複製（全member のSHA）。
- 全7戦 error 0、1手の最大・生成＋初回ともに3秒未満、最大RSS 7.5GiB未満。
- SPR・HG・HR が働くかどうかは合否に使わない（'early' はどの相手でも最初の200秒に働くはず。働いた行は全行の再計算が合っていることを求める）。

## 3. 中身
| 項目 | 内容 |
|---|---|
| 7条件 | H4赤/青、BenchMark赤/青、C0赤/青、自己対戦赤 |
| seed | 28396001〜007（SPR の seed 監査で予約済み、`spr_seed_binding.json` の actual_zip7。試験と同じ binding） |
| job | `actual_ZIP_0`（1戦）→ 全回収・Host独立検査に合格したら `actual_ZIP_1`（6戦）。再POSTは1回まで。期限 12/17 23:59 JST |
| Agent bytes | `spr_source.zip`・`spr_opponents.json`・seed binding は試験の凍結と bytes一致（build時に照合）。提出用ZIPは SPR_candidate.zip の36memberを、S1a〜LCRの提出ZIPと LCD の提出用ZIPを1bitも違わず再現できる形式でまとめ直したもの。LC の提出ZIPとの差は5ファイル（`hg_reference.py`・`hr_reference.py`・`spr_reference.py` を追加、`s1_adapter.py`・`s1_arm.py` を変更）、LCD の提出用ZIPとの差は3ファイル（`s1_adapter.py`・`s1_arm.py`・`spr_reference.py`） |
| 計測器 | SPR の試験と同じ helpers ＋ `c0_reference.py`（LC実ZIP7と同一bytes）を `spr_helpers.zip` に固める |
| 起動 | LCD実ZIP7 の launch.py（slot_gate・一覧と入力の確認のやり直し）で slug 接頭辞 `defence-ai-spz`、lock `controller_lc.lock` |

手元の確認：`test_projection.py`（→ `local_checks.json`）・`test_analyze.py`（SPR の試験の先頭jobの受理記録で模擬）・`test_slot_gate.py`・`test_launch_retry.py`。
未確認：Host の `verify_case` は ZIP7 の実データでしか通せない。先頭 job（H4赤1戦）の全回収・Host独立検査がその確認になる。

## 4. 合格後
- `python3 -B export.py`：`submissions/learnerr0_spr_v120_20261213_experimental.zip` とDesktopへ複製し `submissions/log.md` に記録。
- 公開の枠への投稿はユーザーが決める（案：①安全側〈LC・LCR・LCD のどれか〉②SPR）。凍結 12/18 12:00 JST。
