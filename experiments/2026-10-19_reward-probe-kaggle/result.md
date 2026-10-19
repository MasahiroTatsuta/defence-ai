# 初回283の失敗・全回収

2026-10-19 defence-ai283保存版1は通常1戦完走、詳細側の初期化で失敗。中立性合格0対、性能加算0。

全148原票・7,363,581 bytesをローカルに回収し、inventory全SHA/サイズを照合。API一覧の出力143ファイルとAPIスナップショット5ファイル。ZIPや圧縮原票を含む原本はjob01/recoveredに保持し、大きな配布物・ZIPはGit対象外とする。実4セル・CPU・Private・offline・固定Input/環境を起動時に確認。POST lock、失敗ログ、全原票を保持する。

詳細側のonEpisodeBeginはPython非公開のBasicAACRuler01.getPAliveを呼び、AttributeErrorで停止した。getPHit/getPCrashもC++ソースではPython公開対象にない。Pythonへ公開済みの_getPDownImplへ、元getPHit/Crash/Aliveと同じscale/config/陣営/model引数を渡す修正を行った。Hitだけ相手陣営、Crash/Aliveは自陣営を選ぶ。公開bindingと6通りの引数対応の回帰を追加、軽量14群合格。

修正版は[別のretry1](../2026-10-19_reward-probe-kaggle-retry1/)で通常/詳細を共にfresh processから再実行する。元1完走を新しい対へ流用しない。固定重み・R0係数・seed26110100・3秒/7.5GiB・CPU4・offlineの条件は維持する。
