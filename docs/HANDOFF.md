# 現在地・再開手順

更新: **2026-11-10**。新しいエージェントは [AGENTS.md](../AGENTS.md) / [RULES.md](RULES.md) と本書を先に読む。

**2026-11-11 新研究着手**: ユーザー指示で、凍結R0＋状況依存残差の学習から最終ZIPまで進める。
正本は [研究README](../experiments/2026-11-11_context-residual/README.md) と [再開・省エネ手順](../experiments/2026-11-11_context-residual/RESUME.md)。
CPU初回568/native12/GPU577正常8戦32更新/CPU579実保存recipe検査は全回収・独立検査に合格。失敗原本も保持。
**GPU580 v1は11/11 04:40 UTC受付、本学習7200秒を実行中**。専用controllerが全回収・精算後にCPU資源20→探索160→条件付き追試360→実ZIP7へ接続する。
学習時のcriticキー順を候補ZIPへ保持し、状況別gate/有効候補内の補正診断と最終review ZIP/原票監査も接続。
実trained CPU/性能改善は未確認、R0維持判定は変わらない。使用枠による休止はユーザーの最新指示で解除。待機監視はモデルを使わないscriptへ委譲する。
移行・認証・不足成果物の確認は [AGENT_TRANSFER.md](AGENT_TRANSFER.md)。
従来の詳細な引き継ぎ全文は [HANDOFF_HISTORY_20261110.md](HANDOFF_HISTORY_20261110.md) に無変更保存した。
判断の経緯は [decision_log.md](decision_log.md)。古い数値より、以下の確定票を優先する。

## 結論

**R0を維持。追加学習したCtrain/Pmixは、新版比較でも改善ゲートに不合格。**
競技投稿を行った記録ではない。新たな改善版ZIPは作っていない。

| 段階 | 状態・正本 |
|---|---|
| v1.2.0配布 | 別Input/SHA固定。共有`dist/`は旧版のまま。降下旋回修正・IRST UUID順・座標系取得制限を確認 |
| Source/完全seed | Source531 v1、候補84seedを完全監査して予約、native12/厳密replay24合格 |
| 新版資源・性能 | 資源30＋探索240完走/error0、Policy replay540、全32版4356原票482686422bytesを回収・独立検査 |
| 採否 | 両候補不合格。独立追試540は未起動。旧版/資源/探索/追試を合算しない |
| 現在の実ZIP | `submissions/learnerr0_e30_20261105_ready.zip`、4538975bytes/13 flat、既存R0と同一bytes |
| 残作業 | **R0のv1.2.0実ZIP7戦は未実行**。既存資源・探索を7戦の代用にしない |
| 監視 | 新規工程は終了。旧494/495だけ受付不明の独立監視とCPU2予約を維持 |

### 新版探索の結果

20seedを単位とし、同seedの赤青平均で比較。各方式40試合/相手。表は**候補−R0の平均差±SE**。

| 候補 | B26相手 | A25相手 |
|---|---:|---:|
| Ctrain | −0.139956 ± 0.071058 | −0.144940 ± 0.059904 |
| Pmix | −0.127070 ± 0.049684 | −0.146777 ± 0.052664 |

両候補とも4比較の正2SE・Holm補正・色別悪化禁止を通過せず、候補なしを固定。
混合教師や新版配布だけを原因と断定しない。B26はPmixの学習相手、A25もC0由来で完全未知ではない。

## 確定票と再開先

- [結果・検証範囲](../experiments/2026-11-06_v120-resource-performance/result.md)
- [全工程の完了票](../experiments/2026-11-06_v120-resource-performance/completion.json)
- [独立Decimal/Student積分・全原票再検査](../experiments/2026-11-06_v120-resource-performance/independent_performance_verification.json)
- [R0維持の固定票](../experiments/2026-11-06_v120-resource-performance/selection_freeze.json)
- [実予算精算](../experiments/2026-11-06_v120-resource-performance/actual_budget_settlement.json)
- [資源1.5倍再予測](../experiments/2026-11-06_v120-resource-performance/resource_reforecast.json)
- [Source531/native12完了](../experiments/2026-11-06_v120-native-source/completion.json)
- [84seed予約](../experiments/2026-11-06_v120-native-source/seed_binding.json)
- [元のカード・統計・予算設計](../experiments/2026-11-05_v120-performance-design/design.md)

成果review ZIPはローカルの`experiments/2026-11-06_v120-resource-performance/artifacts/`。
SHA/内容は同rootの`artifact_manifest.json`。GitHubには存在しない場合がある。

## 次の具体的作業

1. `python3 tools/handoff_status.py --verify-local`で状態と主要成果物を読取り確認する。
2. **固定R0の新版実ZIP7戦**を別runnerへ接続する。元の7カード・seed27853000..006・H4/BM/C0両色＋同型戦、
   先頭1戦の全回収ゲート、公式3秒/7.5GiB/CPU4/offline、原本/失敗/POST lock保持を守る。
3. あるいは保存済み240戦から追加学習の低下を読取り診断する。再学習は仮説と全工程予算から設計する。

完了済み`prepare.py`/`supervise.py`/`finalize.py`を状況確認のために再実行しない。
完了票や時計を作り直したり、既存POSTを重複起動しない。

## 変更しない制約

- 全体192hの絶対期限: **2026-11-14 02:57:41 UTC（JST 11/14 11:57:41）**。移行・再起動で戻さない。
- GPU旧消費64,219.225秒/79,200秒（22h）、残14,980.775秒。追加3h×2群は入らない。
- 全将来の論理保持予約17,152,643,825bytes/16GiB。共有失敗34,905,516bytes/128MiBを継承。
- サービスCPU最大5/GPU最大2、新CPU最大3＋旧不明2予約。POST直前にlive枠/Input版を再確認。
- 監視は低負荷script。正常待機にモデルの定期起床を使わない。起動から全回収・独立検査までを一組にする。
- ローカルはIntel Mac/8GB/GPUなし。Ray/ASRCをローカルで起動しない。旧新版標本は混ぜない。

旧監視の実状態は`experiments/2026-11-02_pmix-live-backend/detached_monitor_state.json`とprocessを照合する。
PIDや過去のNo Active Eventsだけで終端を断定しない。2026-11-10時点で旧監視は稼働を確認した。
