# D2 独立追試720（2026-11-22準備）

[設計・判定式](../2026-11-21_d2-design/design.md)（judge.py SHA 39383b42…、初回POST前に固定）。土台W1（[W1実ZIP7合格](../2026-11-20_w1-zip7/result.md)）の通過阻止の担当を、侵入航跡ごとに近い順2機にしたD2を、W1と比べる。

- Agent・計測：W1探索dir（experiments/2026-11-20_w1-exploration）のコードを複製し、腕の組（W1・D2）、担当の決め方の再計算（`helpers/verify_reference.check_match(..., decide=d2.decide)`、D2で増えた担当 `dual_extra`）、Hの相手（W1）だけを変えた。`python3 -B build.py` でD2と土台W1のAgent bytesを `d2_source.zip`、計測helpersを `d2_helpers.zip` に固定。相手W1はW1の提出用ZIP（SHA 54d7eebd…6679）をKaggle側で同一bytesに再現して展開したものだけを使う。
- カード：15job×36戦＝540戦。seed s_u＝28141001+u、u_u＝28142001+u（POST前に監査・予約、`d2_seed_binding.json`）。G＝s_u×{B26,A25}×{赤,青}×{W1,D2}、H＝{s_u,u_u}×{赤,青}でD2対W1。
- 進め方：先頭job `exploration_0` の全回収・Host独立検査（担当・弾温存の規則の全行再計算、例外0、D2の増えた担当2行以上）に合格してから、残り14jobを最大5並列。期限11/23 23:59 JST。
- 判定（`analyze.py`）：`judge_stage(records,'exploration',D2の1試合あたりの増えた担当の行数)`。
- 手元の事前確認：`test_local.py`、`test_check_local.py`（W1探索の実記録をD2へ変換して合格、W1として検査・2機目の漏れ・向きの不一致は不合格。見込み3.5行/試合、W1全840戦では5.1行）、`test_projection.py`。
- 起動・再開：`python3 -B control.py`。通知：`wait_event.py`。分かれ道：`superior`／`noninferior` → 独立追試720、`stop_D2` → 次の案。

## 独立追試としての違い
探索540の判定 `noninferior`（[結果](../2026-11-21_d2-exploration/result.md)）を受けて行う。探索dirと同じコード・同じ `d2_source.zip`・`d2_helpers.zip`・`source_manifest.json`・`d2_seed_binding.json`（bytes一致、探索中に直した `verify.py` の照合許容と `test_tolerance.py` も含む）で、`stage.py`（`PHASE='confirmation'`、60 unit、20job）と `clock.json`（11/25 23:59 JST）だけが違う。seedは s_u＝28143001+u、u_u＝28144001+u。判定は `judge_stage(records,'confirmation',…)` と、探索との弱いほう `final_label`。最終 `superior`／`noninferior` → 実ZIP7（seed 28146001〜007）、`stop_D2` → 次の案。
