# 初回forward内部診断の回収（2026-10-12）

defence-ai238保存版1/kernel138311010はcomplete、19:01:17 JSTに自動回収終了。全90原本（成果物84＋API6）/14,183,629 bytesのSHA、実4セル/image/CPU/Private/offline/Input226 v1＋新版Dataset v1・環境/helper/Agent/重みを再照合した。最新GETでも保存版と一覧84件が一致。ローカルではJSON解析と固定runtime内のsource読取りのみで、torch/モデル/pickle/nativeをロードしていない。

**診断は4成功・4タイムアウトで、計測中立性ゲートは未合格。** capture_onlyの4条件は2.623224〜2.853621秒で成功し、237の同条件と観測/NN/hidden/315state/行動/乱数前後の7群SHAがすべて一致した。cProfile/子Module計測を加えた4条件は3.000502〜3.002388秒でタイムアウトした。最大RSS0.902195 GiB、初回3秒/RSS7.5 GiB・CPU4/Python3.10.12は維持。

計測版も開始入力/乱数は対照と一致したが、全チーム行動が未完了なので行動/hidden/乱数終了状態の中立性は確認できない。重い詳細計測を3秒の同等性検証へ併用する設計はこの環境で成立せず、4失敗を保持した。Kaggleのcompleteは8診断データの保存終了を示し、診断8成功やタイムアウト解消を示さない。

保存された途中記録で、初回attentionのマスク形状検査からのライブラリ初期読込みを確認した。

```text
entity_invariant.ISAB1.mab0
  → multi_head_attention_forward
  → _check_key_padding_mask
  → torch._check_with
  → torch.fx.experimental.symbolic_shapes
  → SymPy
```

| 条件・陣営 | チーム行動 | 1回目forward | マスク検査包含時間 | 1回目forwardの状態 |
|---|---:|---:|---:|---|
| BenchMark・Blue | 3.000670秒 | 2.568084秒 | 2.530719秒 | 完了（4回目forwardで超過） |
| BenchMark・Red | 3.002388秒 | 2.336807秒 | 2.328659秒 | 中断 |
| H4・Blue | 3.001183秒 | 2.423273秒 | 2.415950秒 | 中断 |
| H4・Red | 3.000502秒 | 2.373125秒 | 2.327537秒 | 中断 |

包含時間は重複するため加算しない。3件は途中で中断した部分計測であり、通常版の正確な所要時間へ換算しない。初回forward内でマスク検査が大半を占め、Python/Cの呼出記録にsymbolic_shapes/SymPyのmodule初期化・bytecode読込み・class生成が残った。NNの積和演算やLSTM、torch.loadが主因という根拠は得られていない。

固定runtimeのSHA `a56c1fa…5205`を再検査し、同梱Torchの実装sourceをstdlibで読んだ。`_check_key_padding_mask`はmaskの第0/第1軸サイズを2回検査し、`_check_with`は成功時も先に`symbolic_shapes.expect_true`をimportする。実際に使用したsourceのSHA/行番号/抜粋は[runtime-source/checked_functions.json](runtime-source/checked_functions.json)。関数の実行や依存の再構築は行っていない。

次の短縮候補は、3秒の計測範囲内で通常の整数サイズに対する同じ形状検査を保ち、不要なsymbolic_shapes/SymPyの初期読込みを避ける方法。数値演算・重み・モデル構築時の乱数・mask適用を保持し、symbolic入力等の扱いも確認する。単一変更を別版で固定し、詳細計測を外した厳密一致/冷状態3秒検証→両陣営CPU対戦へ進む。**短縮実装・効果・旧233のタイムアウト解消はまだ未確認。**

Phase 1は完了済み、Phase 2は原因経路の切分けまで進んだ。Phase 2の短縮実装、Phase 3の対戦/同等性検証、Phase 4の新版300戦完了が残る。診断の試合完走/性能追加0、既存Agent/L50/提出ZIP/no_candidate_selected、旧233失敗1件/原本/lockと旧300戦failed_not_evaluableを保持。

監視69157/caffeinate69158は両方終了し、実行中/回収待ち0。追加Save/再POST・Mac常時稼働は不要。今回のPOST/新規対戦/推論/学習/ローカルnative実行は0。

[独立検査と関数別記録](verification.json) / [層別時間CSV](first_forward_modules.csv) /
[最新保存版照合](latest-api.json) / [再検査](audit.py) / [source読取り](read_runtime_source.py) /
[固定計画と実行記録](../2026-10-12_v110-forward-detail/result.md)。
