# N1 探索540（2026-11-23準備）

[設計・判定式](../2026-11-22_n1-design/design.md)（judge.py SHA d909be67…、初回POST前に固定）。土台D2（[D2独立追試](../2026-11-21_d2-confirmation/result.md)、[D2実ZIP7](../2026-11-22_d2-zip7/README.md)）の支援機に高度9,000m保持（pitchだけ）を足したN1を、D2と比べる。

- Agent・計測：D2探索dir（experiments/2026-11-21_d2-exploration）のコードを複製し、腕の組（D2・N1）、N1の記録・検査（`helpers/n1_verify.check_match`：高度保持の全行再計算、土台D2の担当・W1の弾温存は pitch をNNに戻した行で再計算）、deployが実際に使ったpitchの全行照合（`s1_check`）、Hの相手（D2）だけを変えた。`python3 -B build.py` でN1と土台D2のAgent bytesを `n1_source.zip`、計測helpersを `n1_helpers.zip` に固定。相手D2はD2実ZIP7で合格した提出用ZIPをKaggle側で同一bytesに再現して展開したものだけを使う。
- カード：15job×36戦＝540戦。seed s_u＝28151001+u、u_u＝28152001+u（POST前に監査・予約、`n1_seed_binding.json`）。G＝s_u×{B26,A25}×{赤,青}×{D2,N1}、H＝{s_u,u_u}×{赤,青}でN1対D2。
- 進め方：先頭job `exploration_0` の全回収・Host独立検査（規則の全行再計算、例外0、N1の24試合で高度保持が平均100行以上）に合格してから、残り14jobを最大5並列。期限11/26 23:59 JST。
- 判定（`analyze.py`）：`judge_stage(records,'exploration',N1の1試合あたりの高度保持の行数,N1のG試合の300秒前後の支援機の高度の中央値の中央値)`。
- 手元の事前確認：`test_local.py`、`test_check_local.py`（D2探索の実記録をN1へ変換して合格、D2として検査・突破役のpitch変更・自機MWS中の変更・記録の高度の改変・deployのpitchが古いまま・12kmの記録は不合格。見込み449行/試合）、`test_projection.py`、`test_tolerance.py`。
- 起動・再開：`python3 -B control.py`。通知：`wait_event.py`。分かれ道：`superior`／`noninferior` → 独立追試720、`stop_N1` → 次の案。
