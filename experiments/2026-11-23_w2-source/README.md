# W2（支援機の弾温存）の実装と手元検査（2026-11-23、POST前）

[設計案](../2026-11-23_w2-design/design.md) 1章の規則の実装。N1の実装（`experiments/2026-11-22_n1-source`）に1因子を足した。

- `helpers/w2_reference.py`：純粋な判定（stdlibのみ）。支援機でD2の担当でない間、残り弾2発以下なら、護衛（`s1_reference.is_escort_track`）でも侵入航跡（`d2_reference.incoming`）でもない航跡への target を0にする。
- `helpers/s1_adapter.py`：W1の後・N1の前に `_support_reserve` を足した。旗 `SUPPORT_AMMO_RESERVE`（s1_armに無ければ false＝N1のadapterと同じ）。D2の記録が無い・無効なら「担当不明」で何も変えない。例外のときは土台の行動のまま `decision['w2']` に reason='invalid: …'。
- `package.py`：土台はN1の最終判定で決まるので、腕を2つ作る。**W2N**（土台N1、`SUPPORT_ALTITUDE_HOLD=True`）と **W2D**（土台D2、同False）。agent本体と s1/p1/w1/d2/n1_reference はN1候補と同じbytesで、違うのは `s1_adapter.py`・`s1_arm.py`・`w2_reference.py` だけ（`candidate_manifest.json`）。ZIPはGit対象外。
- `test_agent.py` → `local_checks.json`（合格）：
  - 実R0のdeploy全体（stdlibの境界stub）で、元のN1 adapter（実bytes）の行動に、検査内で独立に書いたW2の規則を重ねた期待値と照合。土台N1・D2それぞれ7,520通り。差し替え1,208件はすべてdeployの出力まで届く。MWS中の差し替え640件、護衛の例外296件・侵入航跡の例外416件・D2担当720件を含む。
  - 変異4種（温存1発・3発、護衛の例外なし、侵入航跡の例外なし）はすべて検出。「D2の担当を無視する」変異は区別できない：D2の担当のtargetは必ず侵入航跡で（720件すべて独立に確認）、侵入航跡の例外に含まれるため（等価）。
  - 旗offでN1 adapter（N1腕・D2腕）と3,840通り一致、w2の記録も付かない。判定の例外・D2の記録の無効・合法snapshotなしで何も変えない。単体検査21項目。
- native互換性・性能は未確認（探索の先頭jobで確かめる）。
