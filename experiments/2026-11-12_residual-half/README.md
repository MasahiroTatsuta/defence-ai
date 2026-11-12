# 固定epoch19・補正幅半減案のSource/seed/native検証

ユーザー依頼: 「補正幅半減案のSource固定・seed監査・native検証」「外出するのでできるところまで」。
固定済み重み339テンソルのbytesを保持し、`LOGIT_BOUND = 0.5`を`0.25`へ一箇所だけ変更する。
checkpointには変更の来歴を記録する。学習・報酬・gate/critic/context・target・maskは同じ。

元候補のmodel SHAは09471c6d57be202913e498b9ba629690af0c247aae5dcae5d2769dd53572c143。
半減候補ZIPのSHAは`candidate_binding.json`。候補は性能未確認で、正式選択はR0。

現在は新しいCPU契約検査1job→全原票回収/独立検査→その保存版をSource固定→native12（6job）の範囲。
nativeはB26/H4/C0×赤青×R0/半減候補。最初の2戦ブロックを全回収してから残り5jobへ進む。
全件で公式3秒/7.5GiB/CPU4/offlineを保ち、全観測/NN/hidden/RNGを可逆保存し、通常/計測replay一致を確認する。
CPU契約検査では339テンソル不変・base315一致・補正が厳密に半分・gate/context/hidden/target/mask/critic/RNG一致を実torchで検査する。

単一モデル、監視は30秒script/SSE/300秒無応答検出。新エラー・全工程完了だけモデルへ通知する。
旧494/495の原本と別監視を保持しCPU2枠を予約、新CPUは最大3。
完了済みrunnerを再起動しない。`completion.json`前にnative完了としない。

## 予算の範囲

2026-11-12 04:26 UTC時点で元の55h40mの全工程票は期限に収まらなかった。
今回の検証段階を独立して15h以内に予約し、元の全研究期限11/14 02:57:41 UTCより早い段階期限を`clock.json`へ固定した。
新しい性能試験の実行解放は含めない。nativeの実測後に、全後続工程の再試行・回収・最終ZIPまで残期限へ収まるか再設計する。

保持はSource16MiB＋native42MiB＋全retry50MiB＋metadata16MiB＋review/export16MiB=140MiB。
旧未開始追試1502MiBを新票で再配分し、全保持上界15,724,483,313bytes/16GiB。
元予算・原本・旧失敗は変更しない。新GPU0、旧GPU累計73,986.009秒を維持。
候補ZIPとCPU Source出力・成果reviewコピーは各割当へ計上し、重みをGitへ追加しない。

seed候補範囲は`seed_candidates.json`。全保存設定・ZIP・Notebook・埋込gzip payloadを監査し、重複0の実票を作成してから起動する。
初期化済みadapterは学習し直さないため、既存adapter初期化seedを新規未使用seedとは扱わない。
