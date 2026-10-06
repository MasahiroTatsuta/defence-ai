# EP1：発射可能なNN指令の護衛近傍優先

変更前状態を1bd1eb6で保持。射撃先の配分だけを変える単一仮説を、既存160原票の読取り分析より前にdesign.jsonで固定する。新しいAgent/Notebook/対戦/学習は開始しない。既存軌跡上で規則を再計算する診断で、性能改善の測定ではない。

**設計・解析完了**: 規則をe42ca9fで保存後、全160試合を解析・独立再検算。通常Aの907発射可能判断中111で射撃先差、全194変更入力を検査。全547消費原票SHA・1,679判断CSV・距離順位・入力不変・6条件選出の検査合格。読取り8＋動作8＋未使用seed160比較を固定。実Agent/Notebook未実装・新規対戦/forward/POST/性能追加0。

[結果・解釈・固定計画](result.md) / [次の実装](next_steps.md) / [機械可読検証順](validation_plan.json)。ローカルでの再検査は `.venv/bin/python experiments/2026-10-06_escort-target-ranking/verify.py`。全解析の再生成は同ディレクトリの`analyze.py`を先に実行する。
