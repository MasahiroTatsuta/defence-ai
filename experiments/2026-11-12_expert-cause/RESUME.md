# 再開時の現在地

2026-11-12 JST。今回の「expert集中の原因解析と次案の予算設計」は完了。
正本は[result.md](result.md)、[next_design.md](next_design.md)、[next_budget.json](next_budget.json)。

- CPU614 v1の保存8軌跡×通常/計測replay・256点の機構診断は全回収/独立検査済み。50原票/664,662bytes。完了済みdiagnostic_control.pyを再起動しない。
- 敵航跡ありの集中は学習済みgate中間層と出力層の組合せ。バイアス単独では説明できない。実学習中の発現史と性能悪化との因果は未確認。
- 正式選択はR0。提出用は `submissions/learnerr0_v120_20261111_ready.zip`。今回のreview ZIPは提出物ではない。
- A補正幅半減を優先する設計。B単一expert短時間再学習は代替案。双方とも実行解放・Source公開・seed予約なし。新学習/性能0。
- GPU旧込み73,986.009秒/79,200秒、残5,213.991秒。quota観測の正本はquota_design_observation.json。週の切替でも旧使用量を消さない。
- 全工程A55h40m/B57h10m、最遅着手11/12 04:17:41/02:47:41 JST。元の期限11/14 11:57:41 JSTを延ばさない。再開が遅れた場合はこの案の成立を再計算する。
- 保持再配分は設計段階。旧未開始追試1502MiBと完了探索の余白540MiBを再配分する案。Bは今回の診断44MiB控除後のtraining/export余白も使用。原台帳は不変。
- 旧494/495は受付不明の別監視を継続しCPU2枠を予約。新規CPU最大3、モデルは単一。正常待機はscriptのみ、モデル通知は新エラー/全完了に絞る。

次の実装は新研究rootで行い、旧main580/候補/提出物を変更しない。
Aなら固定339テンソルと変更前後の補正係数を監査、Bなら327テンソル/27969パラメータを実測し、初期R0完全一致・base315不変・実loss経路・学習終了/全回収を検査する。
両案ともSource/完全seed監査・実予約→CPU契約/native→資源予測→固定性能比較→実ZIPまでを新票で接続する。
学習回数や採否条件を予算不足の回避策として緩めない。A/Bの順次実行をこの2つの代替予算から自動的に許容しない。

再集計は `python3 experiments/2026-11-12_expert-cause/analyze.py`。
予算再設計は `design_budget.py`（read-onlyデータから新案JSON生成、POST/原台帳変更なし）。live枠照合の代替にはならない。
