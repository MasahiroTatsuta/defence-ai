# v1.2.0 資源・性能比較の成果

資源30＋探索240を全回収・検証完了。Ctrain/Pmixは改善gate不合格でR0維持。既存提出ZIPは変更していません。

- result.md: 方法・結果・制約・次の課題
- exploration_scores.csv: 探索240の公式raw得点と原票SHA
- independent_performance_verification.json: 全原票再監査、Decimal/独立Student積分検算
- resource_reforecast.json / actual_budget_settlement.json: 最大実測1.5倍と実績
- selection_freeze.json: 候補なし、R0維持の固定票
- code/: 起動・監視・全回収・独立検査と追加helper
- source/: 固定Source531のZIPとmanifest
- original_design/: 元のカード/採否/全工程予算

遠隔原票4,356件（482,686,422bytes）はプロジェクトのruns/*/job01/recoveredに保持し、この小型review ZIPには回収票とSHA参照を収録しています。実行には既存private Input226/270/295/504/531 v1と専用v1.2.0 Datasetが必要です。API認証実値やモデル重みを同梱しません。

このZIPは結果・再開コードの記録です。R0の新版実ZIP7戦は今後の工程で、今回の資源/探索標本を代用していません。
