# SPR の候補（LCD＋突破役の先行、2026-12-13）

[設計](../2026-12-13_spr-design/design.md)。ユーザー指示（12/13）「爆死覚悟で1800〜1900まで上げれそうな案の実装を一回はして下さい」による、大きく狙う案。

## 候補ZIP
- `SPR_candidate.zip`（`python3 -B package.py` で LCD の候補ZIP〈SHA c9afabed…〉から作る。36ファイル、Git対象外）。`candidate_manifest.json` に SHA・member・旗。
- LCD との違いは3ファイル：`s1_adapter.py`（SPR の段 `_sprint` を HR(a) の後・S3(a)/RC の前に追加）、`s1_arm.py`（旗 `SPRINT = True`）、追加の `spr_reference.py`（働く時・脅威・最接近距離・回避の角度の純粋関数）。
  重み・Agent本体・ほかの判断モジュールは LCD と同じbytes。旗が無ければ LCD と同じ行動・判断。

## SPR の段（`helpers/s1_adapter.py` の `_sprint`）
- 働く時：HR の gate が働いている（速攻型を見た）なら 'race'、そうでなければ経過時刻200秒未満なら 'early'。
- 働く機体：S1 の順位の上位2機（S1 用と別の StrikerSwitch(2)）。S1 が介入している行だけ。2機目が L1 の守り役なら外す。P1・L1・PD が旋回を決めた行も外す。
- 旋回＝S1 の迎撃方位＋回避の角度（0, ±15, ±30, ±45° のうち、高く速い相手との水平の最接近距離が30km以上になる最初の角度。目標が70km以内なら避けない）。
  pitch＝高度12,000m保持。'race' で HR の上昇の遅れの間は、高度10,000m未満の機体の pitch を変えない。
- 記録 `decision['spr']`（働いたか・phase・回避の角度・最接近距離の表・変える前と後の turn/pitch・理由）。評価中の例外は LCD の行動へ戻して理由を残す。

## 手元検査（POST0）
- `test_verify.py`（→ `verify_checks.json`、合格）：LCD 探索の実記録10試合（5相手×2）に本物の adapter の `_sprint` を当てた写し 6,713行が、
  Kaggle側の規則検査（spr-screen の `s1_check` → `spr_verify` → `lcd_verify`）を通る（働いた行 2,277・行動を変えた行 1,574・回避した行 117）。
  LC の実記録も通り、改ざん6種と「LCD の行をそのまま SPR として」を拒否する。
- `test_agent.py`（→ `local_checks.json`）：LCD の adapter の手元の模擬対戦（スタブ）で、SPR の adapter の行動が「LCD の行動＋独立に書いた SPR の規則」と全行一致すること、
  旗を外すと LCD と一致すること、境目（199・200秒、高度、70km、30km）、変異8種（200秒→190秒・1機だけ・回避なし・回避の向きの反転・遅れを無視・守り役も・10km→9km・70km→60km）の検出。
- 未確認：Kaggle の native の軌跡（SPR で突破役の位置・高度が変わった後の行）。SPR の試験の先頭jobで確かめる。
