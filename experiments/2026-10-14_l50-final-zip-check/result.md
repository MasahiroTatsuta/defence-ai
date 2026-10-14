# L50最終ZIP：作業開始

計画固定。ZIP生成・Kaggle実行・最終検査はこれから。性能加算0・未提出。

## ZIP静的検査と実行開始

**L50追加候補の最終ZIP検査を開始（2026-10-14 20:18 JST）**: 旧L50固定重み/config/NNを維持し、検査済み初回短縮の__init__.py＋static_mask.pyだけを反映した13ファイルflat、learner50_20261014_candidate.zip（4,539,323 bytes・SHAe5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994）、Desktop一致。指定torch2.7.0公式ソースの内部mask ASTも固定runtimeと一致。実装6139f53・軽量15群合格、固定Inputから実ZIPを同一bytesへ再現するNotebookで246 v1/kernel138662398のBM Red 1戦を開始。実保存4セル/image/CPU/Private/Internet Off/Input226 v1＋新版Dataset v1をGET照合。初回込み3秒/7.5 GiB・warmupなし。最初1戦全原票合格後だけ247のBM Blue/H4赤青3戦へ。検証0/4・実ZIP offline未完了・未提出/性能0、H4維持。監視92081/caffeinate92082稼働、終了までMac電源/通信・蓋を開く。追加Save/POST不要。以下は以前の履歴。

指定PyTorch 2.7.0公開ソースと固定runtimeのmask関数AST 1c2442991bb9d6f1c57d3c4c30a2d5116562128c5975bfca9f0ea593c04bc144は一致。実投稿サーバーに独自変更がないことまでは未確認。初期DEFLATED草稿は未実行で保管、提出候補はZIP_STORED版だけ。

## 246は対戦開始前に検査器エラーで停止

20:26:38 JSTに全95出力＋API6原本を回収し、kernel logからhelpers/probe_h4.pyという欠損参照を確認。Probe本体はprobe_l50.pyとして用意済みだったがNotebookの呼出し名に旧名が残った。環境復元/新版環境照合と実ZIP再現/展開は到達、4関数呼出し/対戦には未到達。完走0/4、確認済み対戦エラー0だが最終検査は未達。旧v1/原本/失敗/lockを保持し、別resumeディレクトリで参照だけ修正して再開する。
