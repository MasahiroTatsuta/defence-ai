# 成果物

[レビューZIP](artifacts/G1_Source_20261113_review.zip) — 19,194,087 bytes / 262 members。
SHA256: `1fa10781ed5e666cb159d5145f4a434f8db511913c9b7354ac5f82038ba7d6f3`。
[結果と限界](result.md) / [完了票](completion.json) / [独立検査](independent_check.json) / [次のnative条件](native_next.md)。

確定Sourceは [defence-ai655 v1](https://www.kaggle.com/code/masahirotatsuta/defence-ai655)（private）。
初回654は失敗のまま保持し、成功へ加算していない。
Source工程の現在状態は `watch_final_state.json`。`live/error.json` は654時点の失敗原本で、655成功後の新エラーではない。
`revision1_frozen/`は変更前41ファイルのSHA保存用。過去のcontrollerを状態確認目的で実行しない。

| 予約目的 | seed（両端を含む） |
|---|---|
| native3枠 | 27971001–27971003 |
| 資源10枠 | 27972001–27972010 |
| 探索20枠 | 27973001–27973020 |
| 独立45枠 | 27974001–27974045 |
| 実ZIP7枠 | 27975001–27975007 |

全85枠は監査・予約済みで未実行。未解放分も別案へ再利用しない。
今回の128実入力再生は既存D1入力の契約検査であり、新seedのlive試合ではない。

レビューZIPは引き継ぎ用。G1_candidate.zipはlive未検証でreadyではない。提出選択は同梱selected_R0の同一R0を維持する。
正常監視用のモデル定期起床は行わず、新規Source工程の全監視は終了した。旧494/495の別script監視は継続。
