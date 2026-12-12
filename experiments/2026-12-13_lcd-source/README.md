# LCD の候補ZIP（LCR＋上昇の遅れ）

設計は [lcd-design](../2026-12-13_lcd-design/design.md)。新しい対戦0、POST0。

## 中身
- `LCD_candidate.zip`（`package.py` で作成。SHA は `candidate_manifest.json`）：LCR の候補ZIP（`../2026-12-11_lcr-source/LCR_candidate.zip`、SHA 9f3a7b08…）から次の3ファイルだけを替えたもの。
  - `s1_adapter.py`：旗 `RAID_STRIKER_CLIMB_DELAY_S` と、HR(a) の段の中の遅れの判定。HR(a) が当たるはずの行で、経過時刻が引き金の時刻＋60秒より前なら pitch を変えず、
    `hr_hold` を `dict(applied=False, nn_pitch, applied_pitch=nn_pitch, altitude, command_deg=None, reason='climb delay')` にする。
  - `s1_arm.py`：説明1文と `RAID_STRIKER_CLIMB_DELAY_S = 60.0` を足しただけ。
  - `hr_reference.py`：`CLIMB_DELAY_S` と `climb_ready(gate_record, t, delay_s)` を足したもの（`verify/` の写しと同一bytes）。
- `verify/lcd_verify.py`：Host・Kaggle の規則検査器。`lcr_verify` の写しに、HR(a) の段の遅れの照合と、遅れの行の数（`hr_hold_delayed`）・引き金＋240秒以降の高度の列を足したもの。

## 手元検査（どちらも合格）
- `test_agent.py` → `local_checks.json`：LCR の検査の stub の世界で、LCD の adapter の各行が、LCR の adapter の同じ行に独立に書いた遅れを当てたものと一致
  （63,360行、遅れの行 1,800・境目の59秒/60秒の行 各288）。旗を外すと LCR・LCH・LC の旗の組で完全一致（1,728の並び）。変異7種（遅れ50・70秒、境目を「より後」、
  高い航跡を初めて見た時刻から、全員の行に遅れ、遅れなし、遅れの後も上がらない）をすべて検出。約15分。
- `test_verify.py` → `verify_checks.json`：LCR 探索の実記録60試合（5相手×12）に遅れを当てた写しを `lcd_verify` が受け入れ、遅れ・保持の数が当てはめと一致。
  LCR の原本は `lcd_verify` が拒否、LCD の写しは `lcr_verify` が拒否。改ざん8種（遅れの中で上がる、遅れの後に 'climb delay'、遅れの行の pitch・高度・指令、支援機に 'climb delay' など）をすべて拒否。

## 確かめていないこと
- Kaggle の native での動作は、探索の先頭jobの全行再計算（`lcd_verify`）で確かめる。性能は探索・追試で測る。
