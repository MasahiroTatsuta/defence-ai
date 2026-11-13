# 次のnative接続で満たす条件

確定Sourceは655 v1（extension SHAはsource_completion.json）。Agent bytesを固定したまま、native計測器は次の保存Notebookコードとして凍結し、追加Source公開jobを増やさない。

このSource段階はlive対戦0、性能標本0。CPU contractの実MotionState/TeamOrigin/nljson検査を、飛行の完走や改善と読み替えない。

- 設計正本は `../2026-11-13_mission-switch-design/design.md`。定数と参照式は同一bytes。補正はdeployのローカルturnコピーだけ。`__init__.py` / Policy / NN / 315テンソル / 射撃 / pitch / mask / safetyはR0のまま。
- `cards.json`の559カードは85予約seedへ対応済み。`prepared_jobs.json`は未解放。今回の`plan.json`にSource1件しか含めない。
- `native_0_R0`（B26赤の通常/計測）全回収→中立性→`native_0_G1`同条件2戦全回収→残4jobの順。両色・selfを含む12戦を完走する。
- deploy後の`_g1_last_decision`を外部計測側で記録する。NNturn/appliedturn、担当名、時刻、mode、距離/候補数、回避優先を分ける。値を判断へ戻さず、記録有無のRNG/NN/hidden厳密replayと可逆ASTを照合する。
- 4機の同じ時刻で担当一致・同時介入<=1、両色で実turn変更、native last_action_obsが実適用turn由来、自機MWS時はR0、残弾/死亡handoffと試合初期化を確認する。初回t=0/4機/護衛の合法共有入力が揃わなければ黙認しない。
- 護衛共有MWSを補完しない。敵のtruth/IRST順序/内部オブジェクトから敵IDや護衛警報を取らない。
- native/資源の実軌跡でINTERCEPTがなければ探索を解放しない。同seedで定数を調整して迎撃を作らない。
- Agentの追加状態はインスタンス内。validateと時刻巻戻りで初期化する。保存/復元やvirtual simulatorへ拡張する場合の追加state serializationは未検証（現R0はvirtual simulator無効）。
- 3秒/7.5GiB/offline/全原票の条件を維持する。現pilot320MiBはSourceを含む総予約であり、次段階で二重加算しない。
- 元期限は2026-11-14T02:57:41.860551+00:00、pilot段階期限はclock.json。Source完了時点で残native/資源/retry/queue/auditが収まるか再計算し、POST直前にInput/live枠を再確認する。全67hの性能工程は未解放。
- 監視は既存と同じ30秒script。正常な途中完了はscript内で処理し、新しい未解決エラー・全完了だけ通知する。旧494/495のCPU2予約を維持する。
