# 初回行動の内訳計測（事前固定）

変更前コミットは7d786f3。新版基準評価の失敗1件と180正式/15部分完走の原本を保持する。
まず通常の初回行動を測り、実測前に短縮箇所を決めない。

- Input226保存版1と新版Dataset版1、固定image/CPU4/Python3.10/offline、L50/Agent/ZIPのSHAを継承。
- 失敗seed26101242を固定し、L50対BenchMark/対H4の赤青4条件を使う。
- 各条件でcapture_only→phase_timingの順に、別の冷状態processで最初のL50チーム行動だけを実行。計8診断、全体1時間上限。
- 行動制限3秒/RSS7.5 GiBを維持し、事前warmupなし。全試合完走や性能評価とは数えない。
- 通常Policy/NN/評価コードは改変せず、実験helperから呼出しを観察。計測はメモリ内に保持し、保存・SHA計算は3秒の測定終了後。
- モデル構築、torch.load、load_state_dict、root forward、分布生成、sampleを測る。構築内のGenericLayers.makeLayerも観察し、包含時間と加算時間を区別する。
- 観測、NN入出力、モデルstate315テンソル、hidden、行動、Python/numpy/torch RNGの前後SHAを同CPUの対で照合する。計測版の実行時間短縮やタイムアウト消失を採用根拠にしない。
- タイムアウトは診断データとして全ログ/途中spanを保存し、成功やエラー0に置き換えない。両方完了した対だけ中立性を確認できる。失敗・不一致があれば計測ゲートは未合格。
- 全原本・実保存版/4セル/image/Input/Private設定を回収し、stdlibで独立検査。GET回収のみの監視、同版への再POSTなし。
- 新slugは自己所有一覧で不存在を確認し、旧234〜236の未開始枠を再利用しない。予定237版1、POSTは一度。

診断性能追加0/no_candidate_selectedを維持。短縮案は内訳の回収後に別途固定する。
実装の軽量検査成功後に新診断を開始し、自動GET回収まで継続する。
