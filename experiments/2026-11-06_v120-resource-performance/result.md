# v1.2.0 資源30戦・予算再確認・性能比較への接続

2026-11-06。Source531 v1、native12/厳密replay24の完了票、完全seed監査・84値の予約、設計の固定カードと採否を継承する。共有dist/Agent/重み・既存ready ZIPは変更しない。今回の起動範囲は資源30と、最大実測×1.5の全予算ゲート通過時だけ探索240。独立追試540と実ZIP7は将来予約を保持する。

資源はR0/Ctrain/Pmix×H4/C0/A25/B26/BenchMark×赤青の30。最初H4赤の3方式ブロックを全API回収・独立検査してから残27へ進む。同一block内のCPU・初期物理・manager/factory設定・Source/全member SHAを照合。各対戦はfresh process、CPU4、offline、cold行動3秒・生成＋初回3秒、RSS7.5GiB、1試合1800秒を維持する。

Source531のNN計測/型付きcodecをそのままInputから読み込む。H4/BenchMarkも含む外部Policyの実観測・行動・全RNG境界を保存し、別processで通常/計測を厳密replayする。ルール側は外部Policyのreplayであり、native Agent内部の再生を行ったとは主張しない。観測bufferのXOR差分は可逆で、従来形式より圧縮量が小さい場合だけ採用する。全12既存native原票の全recordを復元してbit一致を検査する。敵内部情報やforced sensor/controlをAgentへ注入しない。

容量はnative完了後の共有失敗消費34,905,516bytesを引継ぎ、全将来予約17,152,643,825bytes/16GiBを維持。正常1件4MiB・全API/host固定費1MiB/job、共有失敗128MiB、旧nativeと合算metadata8MiB、空き12GiB。Source/重み/helperの重複をOutputへ作らず、Input531と追加helperは/tmpを使う。GPU追加0。

全体192hは旧準備起点2026-11-06 02:57:41 UTCから不変。資源は今回の準備起点からbase8h/hard16h、探索は最初の開始からbase48h/hard60h。Notebookは最大6h、通常実行上界は各1800秒×件数＋非対戦1800秒で、検査・replayも非対戦枠へ含める。実際のPOST→全回収時間・case全工程・全保存量の各条件最大×1.5を使い、探索/追試・待機・再試行・最終ZIPまで再予測する。超過なら性能POSTを閉じ、得点を見て予算や採否を緩めない。

探索はB26/A25各20seed×赤青×3方式＝240。各相手の先頭完全3方式blockを全回収後だけ残りへ進み、全240完備後にseed単位で正2SE・色別負2SE禁止・4比較p最大値/2候補Holm=.025を適用する。資源得点・旧版標本・探索と追試を合算しない。候補が選ばれた場合は重み・選択証拠を固定し、独立追試前の候補とだけ扱う。

監視/API/SSE/300秒無進捗再POST/全回収は30秒スクリプトへ任せ、モデルは全工程完了・新エラーだけ通知を待つ。旧494/495は受付不明の監視を継続しCPU2枠を別予約、新規は最大3並列。実行状態は`supervisor_state.json`、原本は`runs/*/job01/recovered/inventory.json`、資源結果は`resource_completion.json`と`resource_reforecast.json`、探索完了は`completion.json`で認定する。
