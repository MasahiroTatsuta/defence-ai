# G1 Agent / Source / 新seed監査

2026-11-13。設計正本 `../2026-11-13_mission-switch-design/` を実装する段階。
変更前commit: ae78eb3a7f2b8408a850d4ec6f7e4dffab0882c3。
R0のNN・重み・hidden・射撃・上下は固定し、合法観測から選ぶ1機のturnだけを変更する。
今回の解放範囲はSource CPU contractまで。native/資源/性能は個別gate未通過。
既存キャッシュと原票を変更・削除しない。新GPU・学習・競技投稿は行わない。

完了: Source655 v1 / 新85seed予約 / CPU契約検査合格。成果物入口は [DELIVERY.md](DELIVERY.md)、正本は [result.md](result.md)。
現在状態はwatch_final_state.jsonを優先する。live/error.jsonの654失敗原本は保持している。
