# 期限内のG1性能比較・全工程予算

[設計](design.md) / [全工程票](full_pipeline_budget.json) / [実測再予測](resource_projection.json) / [独立検査](independent_check.json)。

探索160＋全回収/独立監査＋同一R0最終出力を17hに固定。G1採用に必要な独立360＋実ZIP7は元期限へ入らないため未解放。探索有望でもR0を維持する。

```bash
python3 experiments/2026-11-13_g1-deadline-performance/admission.py
```

読取り専用。現在の時計/保持を確認し、POST・起動解放票の生成は行わない。最遅の準備開始は2026-11-13 09:57:41 UTC / 18:57:41 JST。`completion.json`は**設計の完了**で、160戦を実施した証拠ではない。

このコマンドは準備前の全17hを検査する。準備完了後のPOST時は、接続するcontrollerが保存済みの実開始/完了票から未消費工程だけを別計算し、時計を取り直さず照合する。

今回8MiBだけ発効。後半448MiBは未発効提案。追加CPU/Source retry0、追加GPU/学習/競技投稿0。全量原票の前半正本は隣の`2026-11-13_g1-native-resource/`を保持する。
