# W1 独立追試720（2026-11-20準備）

[設計・判定式](../2026-11-19_w1-design/design.md)（judge.py SHA 2fea700f…、初回POST前に固定）。土台P1（[P1実ZIP7合格](../2026-11-20_p1-zip7/result.md)）に、突破役の弾温存（残り2発以下なら護衛と識別できない航跡へのtargetを0）を足したW1を、P1と比べる。

- Agent・計測：P1探索dir（experiments/2026-11-19_p1-exploration）のコードを複製し、腕の組（P1・W1）、W1の記録・検査（`helpers/w1_verify.py`、`w1_reference.py`）、Hの相手（P1）だけを変えた。`python3 -B build.py` でW1と土台P1のAgent bytesを `w1_source.zip`、計測helpersを `w1_helpers.zip` に固定（`source_manifest.json`）。相手P1はP1の提出用ZIP（SHA 082d7788…b61d）をKaggle側で同一bytesに再現して展開したものだけを使う。
- カード（`make_plan.py` → `plan.json`）：15job×36戦＝540戦。unit u（0〜44）は seed s_u＝28131001+u と u_u＝28132001+u（POST前に監査・予約、`w1_seed_binding.json`）。
  - Gブロック8戦：s_u × {B26, A25} × {赤, 青} × {P1, W1}
  - Hブロック4戦：{s_u, u_u} × {赤, 青}、W1が相手P1と対戦
- 進め方：先頭job `exploration_0` の全回収・Host独立検査に合格してから、残り14jobを最大5並列。再試行は2jobまで。期限は11/22 23:59 JST（`clock.json`）。
- Host検査（`verify.py`）：P1と同じ全原票SHA・公式制限・NN厳密replay・S1の役・P1の差し替え規則に加え、W1の差し替え規則（`helpers/w1_verify.check_match`：W1の前の値＝P1の後の値、突破役・残り2発以下・護衛でない航跡だけtarget=0、境界は護衛識別の閾値の丸め範囲だけ）、P1・W1の評価の例外0、先頭jobではW1の差し替え3行以上。
- 判定（`analyze.py`）：受理済みの540戦を `judge.py`（SHAを照合）へ渡して `judge_stage(records, 'exploration', W1の1試合あたりの差し替え行数)`。補助集計は判定に使わない。
- 手元の事前確認：`python3 -B test_local.py`、`python3 -B test_check_local.py`（P1探索の実記録でW1変換・7種類の違反を判定、見込み：P1全360戦で11.0行/試合）、`python3 -B test_projection.py`。
- 起動・再開：`python3 -B control.py`（POST済みは再POSTしない）。通知：`wait_event.py`。完了票：`all_cases_completion.json`、異常：`live/error.json` / `live/post_error.json`。
- 分かれ道：`superior` / `noninferior` → 独立追試720（seed 28133001〜／28134001〜）。`stop_W1` → W1は打ち切り、次の案へ（期間内は改善を続ける）。

## 独立追試としての違い
探索540の判定 `noninferior`（[結果](../2026-11-20_w1-exploration/result.md)）を受けて行う。探索dirと同じコード・同じ `w1_source.zip`・`w1_helpers.zip`・`source_manifest.json`・`w1_seed_binding.json`（bytes一致）で、`stage.py`（`PHASE='confirmation'`、60 unit、20job）と `clock.json`（11/24 23:59 JST）だけが違う。seedは s_u＝28133001+u、u_u＝28134001+u。判定は `judge_stage(records,'confirmation',…)` と、探索との弱いほう `final_label`。最終 `superior`／`noninferior` → 実ZIP7（seed 28136001〜007）、`stop_W1` → 次の案。
