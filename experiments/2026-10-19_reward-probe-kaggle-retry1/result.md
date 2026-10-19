# 284の失敗原票を全回収

2026-10-19 defence-ai284保存版1は通常1戦完走、詳細側はonEpisodeBeginのalive検査でIndexError(map::at)となり停止。全148原票7,366,955 bytesを回収し、API inventoryとnative run inventory37本の全SHA/サイズ・ファイル集合を照合した。POST lock/失敗/通常完走の原票を保持する。

前回の非公開メソッド呼出しは公開_getPDownImplへ修正済みだが、通常戦闘機はこのルーラーのelimination対象外でscaleがないため、通常機の生存点照会が余分だった。元C++のalive枝と同じisAlive/isToBeConsideredForElimination条件へ絞り、対象外機への照会を拒否する回帰を追加。軽量15群合格。

[再実行2](../2026-10-19_reward-probe-kaggle-retry2/result.md)で同条件の通常/詳細2戦を完走・独立監査合格。この旧通常1戦は新しい対へ流用しない。監視/SSE/caffeinate終了、性能追加0。
