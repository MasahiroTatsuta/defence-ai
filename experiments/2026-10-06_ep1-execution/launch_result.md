# EP1最初1対を開始・段階監視中

**回収追記（2026-10-06）**: 124 v1はerror、通常A 1戦は完走したがNN後/行動選択後RNGの同一要求で停止。後続未開始、監視終了。[全回収・独立検証・次の修正](../2026-10-06_ep1-recovery/result.md)を参照。以下は開始時点の記録。

2026-10-06 11:22:06 JST、[defence-ai124](https://www.kaggle.com/code/masahirotatsuta/defence-ai124) 保存版1 / kernel 137257992 をPOST一度で開始し、GETでrunningを確認。実行版はa421c34、保存実4セルSHA・指定旧image・CPU/Private/Internet Off/TPU Off・Input defence-ai4 v2/11 v1/98 v1を照合済み。post_once.lock保持、追加Save/POST不要。

seed26100510/Red/H4の通常A_reference→EP1_readonly、2試合を同じNotebook/CPUで実行する。最初1対の保存通常Aとの全物理/行動/観測/RNG/結果一致と、新しい対の全NN入力/実引数/logits/hidden bytes一致を独立原票検査する。成功後のみ残り6読取り、全8読取り後のみ8動作、全16診断後のみ160比較を最大2系統で自動継続する。異常なら全新規開始を停止し、他の実行中成果物も回収する。

11:22:06 JST時点、診断0/16・性能0/160検証、2実行中・174後続待機。最初の実完走・側録中立性・改善は未回収。監視PID70735 / caffeinate PID70736の生存を確認。Macの電源・通信・蓋を開けた状態を維持する。controller_state.jsonとcontroller.logは更新中の運用原本。

26 Notebookの予定slugはdefence-ai124..149。149は全段階合格した場合の探索最終予定で、途中異常なら後段は開始しない。通常A/Agent/L50/ZIP/no_candidate_selectedと旧122等のerror/failed/原本/lockを保持。性能標本へ旧結果・診断を加えず、自動採用しない。
