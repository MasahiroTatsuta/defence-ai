# 初回forward内部の切分け（2026-10-12）

**238内部診断を全回収、計測版4件はタイムアウト（2026-10-12）**: defence-ai238 v1/kernel138311010 complete、90原本/14,183,629 bytesの全SHA・実4セル/image/CPU/Private/offline/Input版・環境/Agent/重みを再照合。capture_onlyの4件は2.623224〜2.853621秒で成功し237同条件の観測/NN/hidden/315state/行動/乱数前後SHAすべて一致。詳細計測版4件は3.000502〜3.002388秒で超過、4成功/4失敗・diagnostic_gate_not_passed、全4対の出力中立性は未確認。最大RSS0.902195 GiB。途中cProfile/層別spanにattention→_check_key_padding_mask→torch._check_with→symbolic_shapes→SymPy初期読込み（マスク検査包含2.327537〜2.530719秒）を確認。固定runtimeのSHA/同梱Torch実コードも読取り照合し、成功サイズ検査でもsymbolic_shapesを先にimportする経路を確認。Phase 2は原因経路切分けまで、次は同じ形状検査・数値計算を保ち不要な初期importを避ける単一短縮案。短縮実装/効果/旧233解消は未確認。試合完走/性能追加0、旧233失敗1件/旧300戦failed_not_evaluableとAgent/L50/ZIP/no_candidate_selectedを保持。19:01:17 JST自動回収完了、両PID終了・実行中/回収待ち0、追加Save/POST・Mac常時稼働不要。今回POST/対戦/推論/学習/ローカルnative0。以下は以前の履歴。
[全回収・未合格ゲート・実装source確認](../2026-10-12_v110-forward-detail-recovery/result.md)。以下は開始時の固定条件。

**初回forward内部の8診断を238で開始（2026-10-12 18:53 JST）**: 変更前14ec28d/計画a2a6c18/実装323a709と軽量11群・旧Policyテスト合格後、defence-ai238 v1/kernel138311010へPOST一度。実保存4セル/image/CPU/Private/offline/Input226 v1＋新版Dataset v1をGET照合しrunning。237の4同CPU対厳密一致を保持し、同seed26101242・対BM/H4赤青・capture_only/phase_timingの8冷processで、子Module.forwardの包含spanと最初のroot forwardだけのcProfile（関数自己/包含時間・呼出元）を追加する。forward hook/warmupなし、初回構築/重み読込み込み3秒/RSS7.5 GiB。診断検証0/8・性能0、内部原因/短縮案の効果は未確認、既存Agent/L50/ZIP/no_candidate_selectedと旧233失敗1件/旧300戦停止を保持。監視69157/caffeinate69158がGET全回収・独立検査まで継続、追加Save/再POST不要、終了までMac電源/通信と蓋を開いた状態を維持。以下は以前の履歴。
[受理](job01/launch/accepted.json) / [監視状態](controller_state.json)。以下は固定条件。

変更前14ec28d、計画a2a6c18。237で最初のforwardが約1.9秒、同じチーム行動の残り3回は1回約0.02〜0.04秒だったため、初回だけの負担を特定する。

元のAgent/L50/提出ZIP/固定runtimeを保持し、8冷processの同CPU診断を用意した。計測版は子Moduleのforwardを戻り値不変のinstanceラッパーで計測し、最初のroot forwardだけcProfileを開始/停止する。forward hookを増やして高速経路条件を変えない。包含span・Python/C関数の自己/包含時間・呼出元を測定後にJSON保存する。ローカルはstdlib/スタブのみで、torch/native/pickleをロードしない。

失敗seed26101242・対BenchMark/H4・赤青のcapture_only/phase_timing計8、初回モデル構築/読込み込み3秒/RSS7.5 GiB、CPU4/Python3.10.12/offline/Privateを維持する。全4対の観測/NN/hidden/315state/行動/乱数前後SHAが完全一致した場合だけ計測中立性を確認する。計測追加によるタイムアウトも失敗として保存し、時計を外せば通ったことを短縮の証明にしない。

内部原因と短縮効果は実計測後に判定する。依存関係や数値計算を変える短縮案の採用はまだ行わない。診断は最初のチーム行動で終了し、試合完走/性能追加0/no_candidate_selected、旧233の失敗1件と旧300戦停止を保持する。

実装/軽量検査を保存してから新defence-ai238保存版1を一度開始し、GET監視で成功/失敗原本の回収・独立検査まで継続する。実際の受理/実行数はlaunch/controller記録を参照する。開始後に追加Save/再POSTは不要。

[固定計画](plan.md) / [軽量検査](verification.json) /
[4セルNotebook](../../kaggle_nb/notebooks/v110_forward_detail.ipynb)。
