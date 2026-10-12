# 配布版1.1.0のH4・Learner-50基準評価（事前固定）

変更前の状態は `eaf74d5`。新版CPU診断7戦の成功を受け、別の50 seedで300戦を実行する。
診断7戦・旧版の成績は性能標本に追加しない。Agent・L50重み・提出ZIPは変更しない。

- seed `26101210`〜`26101259` を固定。各seedでH4対BenchMark、L50対BenchMark、L50対H4を赤青各1戦、計6戦。
- 共通seedの6戦を同じNotebookに置き、seed単位の対応関係を保持する。10 Notebook×5 seed×6戦＝300戦。
- 主評価はL50対H4の赤青平均スコアの0.5との差。副評価は共通BenchMarkへのL50−H4の対応差。
- 集計単位は各seedの赤青平均。平均とSEは独立50 seedから計算し、100試合を独立100標本とは扱わない。
- 各条件のスコア平均/SE、勝敗、陣営差、全エラー数、最大行動時間/RSSを報告する。
- 優位性は全300戦と原票検査成功後に確認する。主評価が正2SE以上で副評価に負2SEの悪化がなければ独立追試候補まで。自動採用はしない。
- seed対の平均順序を事前交互配置する。途中成績による増減・順序変更・seed選別はしない。
- 最初の30戦の全回収・環境/原票合格後に残9 Notebookを最大2並列で開始する。失敗時は新規開始を止め、他の実行分も回収する。POST再送・同slug上書きはしない。

InputはPrivate `defence-ai226` 保存版1の検証済み新版runtime/固定ZIPと、新版Private Dataset版1。
固定image・Python3.10・CPU affinity最大4・GPU/TPUなし・Internet Off・3秒/7.5GiBを守る。
新9wheelのinstalled bytes・固定ZIP/Agent/評価コードのSHAを毎Notebook確認し、各試合は別processで初回ロード込み測定。
native wheel再インストール済みのruntimeを復元し、旧runtimeを追加でインストールしない。
乱数はrandom/numpy/torchとシミュレータを同じseedに固定する。warmupは行わない。
既知TF metadata競合2件は環境記録を保持し、これを最終投稿環境の全確認とは扱わない。

Notebookは各4時間上限。直近7戦の対戦処理は52〜274秒/戦で、30戦はおおむね1〜2時間を見込む。
全工程は通信/CPU待ちを含め半日程度を見込み、監視は24時間を上限にする。
新runtimeの再圧縮/出力は行わず、固定InputのSHAと確認記録を出力する。
ローカルでは標準ライブラリの生成・原票集計・回収制御検査だけを行い、ASRC/torch/Rayはロードしない。
