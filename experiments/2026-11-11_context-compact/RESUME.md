# 再開先

Solの使用枠20%/15%自主停止ルールは解除済み。単一モデル、正常待機はscriptのみ。
元研究の学習83試合/11,519更新・全回収・CPU semantic/native検査は完了済み。再実行しない。
記録の可逆圧縮で資源gateの容量障害を解消し、同一候補の未実行性能比較へ接続する。詳細はREADME。

`live/comparison_controller.json`のPID、`live/comparison_error.json`、`research_completion.json`が実状態。
`comparison_control.py`は既存attempt/POST lockを維持して監視を引き継ぐ。無応答300秒・全API回収・独立検査を省略しない。
終端時は`result.md`/`final_artifact.json`/`final_review_manifest.json`。成果reviewには採用ZIPと固定学習候補ZIPを含む。
使用済み完了runnerを状態確認のために起動しない。エラー時は原票を確保し、凍結releaseの旧版を保存してから必要な修正を別版へ適用する。
