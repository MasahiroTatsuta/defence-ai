# D0全8戦の実測・全回収・中立性検証が完了

[結果と検証範囲](result.md) / [全体完了票](overall_completion.json) / [4条件の項目別CSV](analysis/all8/terms_all_conditions.csv)

残6戦はdefence-ai286 v1で完走・全回収・独立監査合格。最初の285と合わせて8戦・4対、25,125項目配賦を照合。今回のプログラムエラー0。全監視/SSE/caffeinate終了、実行中/未開始/回収待ち0。

同じseed26110100・重みZIP・R0係数・検査済み計測byte・3秒/7.5GiB・CPU4/offline/coldを維持。Nativeの最初1対と保存版証拠を再監査してからremaining段階を実行した。学習/性能比較/提出は未開始、性能加算0。

接続はbuild.py/launch.py、30秒状態監視と全回収はwatch.py、保存版照合と独立監査はrecover.py/audit_remaining.py。analysis/summarize_all.pyは両保存版の全回収合格後だけ集約するローカルstdlib処理。
