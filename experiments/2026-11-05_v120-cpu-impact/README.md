# v1.2.0 CPU疎通と隔離影響診断

ユーザー報告の11/5 ready公開点1654.8624489140252をuser_public_rating.jsonへ記録した。サーバー原票・投稿ID・ZIP SHAは未照合。手元の対象ZIPは従来R0と同一SHA62b9283d…77ee13で、点の変化を重み改善や新版の効果へ帰属しない。

本件は共有dist/Agent/旧Inputを変更せず、専用Private Dataset asrc-simulator-v120-20261105 v1の全11ファイルをGET/全SHA検査し、固定image・Python3.10・CPU4・offline・3秒/7.5GiBで実行する。GPU追加0・公式投稿0。最初のBenchMark同士1戦を全API回収・独立検査してから、R0対BM/H4、H4対BMの赤青6戦へ進む。new CPU最大2並列、旧494/495に2枠を保守予約する。

影響診断は同一CPU Notebookでv1.1.0/v1.2.0の各9wheelをforce-reinstallし、それぞれ別Python processでinstalled native全bytesを照合する。各版同じseedを3反復し、初期物理・両版CPU一致を確認する。

- nativeコントローラに左右30/90度・降下0/20度を指示し、初回角速度と5秒の単機native運動積分を記録する。対戦のRuler/時計/交戦を進める評価ではない。左右pitch-rate差1e-8rad/s、単機高度差1mmは診断表示の事前閾値で、採否境界には使わない。
- IRSTの隔離fixtureでは外部から探知range/FORを無制限にして観測を確保し、UUID順・方向列と反復差を記録する。実対戦・提出Agentへその変更や観測を注入しない。
- 実R0のAgent関数で観測航跡を特徴へ変換し、同一hidden/重みのNNでIRST行とmaskを同時に逆順/置換する。finite logits差をatol/rtol各1e-5で確認する。長期hiddenの影響や未知の観測全般を保証する検査ではない。
- Agent accessorのgetCRS/getCRSes拒否と、getLocalCRS/getRootCRSの正規経路を確認する。これは隔離診断で、観測外情報を提出Agentの判断へ利用しない。

旧追試未開始の予約成分から768MiBを配分し、16GiB・GPU22hの総上限を維持する。Input/展開/roundtrip192MiB、通常原票256MiB、再試行256MiB、metadata64MiB。12時間期限はDataset最初のPOSTからで再開で戻さない。runtime bundleを新規出力せず、原票と設定・native証明・ログだけを全回収する。

初回520は新版nativeと実対戦の完走後、計測票のdistribution_versionが1.1.0のままという生成不具合でNotebook検査が失敗した。30原本（API5を含む）を全回収し、成功標本へ加えない。隔離result_metricsの版ラベルを修正し、同seed・同Agent/重み/制限で521へ再試行。元のPOST lock・保存セル・失敗原本を保持した。版ラベルの固定回帰を追加している。

通常監視はsupervise.py/follow.py/response_watch.pyの30秒スクリプトに任せ、300秒無進捗時の同条件再POSTを予約枠内で行う。全旧版を回収してから段階完了。モデル向けはwait_event.pyの新規エラーまたは全完了だけ。再開先はsupervisor_state.json・各first/rest/impact_state.jsonとruns/*/job01原票。

診断7戦と隔離機構テストは強さの標本へ加算せず、旧新版を混ぜて平均/SEを出さない。多数戦による新版性能と再学習判断は、この診断の完了後の課題とする。
