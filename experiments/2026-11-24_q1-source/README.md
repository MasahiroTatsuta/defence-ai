# Q1（支援機の接近速度の射撃規律）の実装と手元検査（2026-11-24、POST前）

[設計案](../2026-11-24_q1-design/design.md) 1章の規則の実装。W2の実装（`experiments/2026-11-23_w2-source`、W2の提出用ZIPと同一bytes）に1因子を足した。

- `helpers/q1_reference.py`：純粋な判定（stdlibのみ）。支援機（突破役でない、D2の担当の有無によらない）は、狙う航跡が護衛（`s1_reference.is_escort_track`）でなく、自機と航跡の3次元の位置・速度から計算した接近速度が300m/s未満なら target を0にする。ちょうど300は撃てる。距離0・自機の値が有限でないときは例外（adapterが土台の行動のまま `invalid` を記録）。
- `helpers/s1_adapter.py`：W2の後・N1の前に `_support_closing` を足した。旗 `SUPPORT_CLOSING_DISCIPLINE`（s1_armに無ければ false＝W2のadapterと同じ）。記録は `decision['q1']=dict(applied, nn_target, applied_target, closing, escort_track, reason)`。
- `package.py` → `Q1_candidate.zip`（SHA 4ab338b0…8c94、4,016,500bytes、22 members、Git対象外）。腕は1つ（旗はW2の提出用ZIPと同じ＋`SUPPORT_CLOSING_DISCIPLINE=True`）。W2の提出用ZIP（SHA dd6683f4…05ec）と違うのは `s1_adapter.py`・`s1_arm.py`・`q1_reference.py`（追加）だけ（`candidate_manifest.json`）。
- `test_agent.py` → `local_checks.json`（合格）：
  - 実R0のdeploy全体（stdlibの境界stub）で、元のW2 adapter（W2 sourceの実bytes）の行動に、検査内で独立に書いたQ1の規則を重ねた期待値と照合。土台の旗2通り×8,480通り。差し替え1,966件はすべてdeployの出力まで届く。MWS中694件・D2担当820件を含み、護衛の例外472件・接近が速くて残した554件・W2が既に0にした1,376件。接近速度は5区分（<0、0〜150、150〜300、300〜450、≥450）すべてに例があり、記録の値は独立計算と1e-9以内。
  - 変異6種（閾値150・450、護衛の例外なし、突破役にも適用、水平だけの接近速度、D2担当を除外）はすべて検出。
  - 旗offでW2 adapterと4,224通り一致、q1の記録も付かない。判定の例外・合法snapshotなしで何も変えない。単体検査21項目（境界300ちょうど、3次元の接近、不正な入力の拒否を含む）。
- native互換性・性能は未確認（探索の先頭jobで確かめる）。
