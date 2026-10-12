# 初回forward内部の切分け（2026-10-12）

変更前14ec28d、計画a2a6c18。237で最初のforwardが約1.9秒、同じチーム行動の残り3回は1回約0.02〜0.04秒だったため、初回だけの負担を特定する。

元のAgent/L50/提出ZIP/固定runtimeを保持し、8冷processの同CPU診断を用意した。計測版は子Moduleのforwardを戻り値不変のinstanceラッパーで計測し、最初のroot forwardだけcProfileを開始/停止する。forward hookを増やして高速経路条件を変えない。包含span・Python/C関数の自己/包含時間・呼出元を測定後にJSON保存する。ローカルはstdlib/スタブのみで、torch/native/pickleをロードしない。

失敗seed26101242・対BenchMark/H4・赤青のcapture_only/phase_timing計8、初回モデル構築/読込み込み3秒/RSS7.5 GiB、CPU4/Python3.10.12/offline/Privateを維持する。全4対の観測/NN/hidden/315state/行動/乱数前後SHAが完全一致した場合だけ計測中立性を確認する。計測追加によるタイムアウトも失敗として保存し、時計を外せば通ったことを短縮の証明にしない。

内部原因と短縮効果は実計測後に判定する。依存関係や数値計算を変える短縮案の採用はまだ行わない。診断は最初のチーム行動で終了し、試合完走/性能追加0/no_candidate_selected、旧233の失敗1件と旧300戦停止を保持する。

実装/軽量検査を保存してから新defence-ai238保存版1を一度開始し、GET監視で成功/失敗原本の回収・独立検査まで継続する。実際の受理/実行数はlaunch/controller記録を参照する。開始後に追加Save/再POSTは不要。

[固定計画](plan.md) / [軽量検査](verification.json) /
[4セルNotebook](../../kaggle_nb/notebooks/v110_forward_detail.ipynb)。
