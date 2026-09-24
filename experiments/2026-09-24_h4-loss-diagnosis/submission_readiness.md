# 固定Learner-50の提出前確認（2026-09-24）

候補は`submissions/learner50_20260923_candidate.zip`。同一コピーがDesktopにある。
4,536,157 bytes・ZIP直下12ファイル、SHA256:
`a9044de9fb2d1d6feaaf4e656c9b4ace20089927f4f219def75d1ad0014f8d54`。
重みはLearner-50、SHA256:
`0a7bf60861232bcc8577ba11ff2d4bf91740666c46f8fbe418d240936840de4d`。
診断中の変更なし。新しいZIPは生成していない。

| 項目 | 確認結果・残作業 |
|---|---|
| ZIP形式・サイズ・必須4関数 | 確認済み。12ファイルは直下、64MB未満、実環境で4関数確認 |
| オフライン動作 | defence-ai5保存版2、CPU・Internet Off metadata照合、BenchMark/H4×赤青計8戦エラー0 |
| 行動時間 | 初回含む最大2.538640秒、3秒まで約0.461秒。以後の最大0.169574秒。他環境の速度保証ではない |
| メモリ | 最大0.937 GiB、7.5 GiB未満 |
| コード・重み・ZIP | 160戦追試の実体、Kaggle出力、ローカルとDesktopのhashを照合済み |
| 指定ライブラリ | 指定版import/演算は通過。TensorFlowのnumpy/typing-extensions依存不整合2件は残る |
| 性能 | 160戦追試では対H4の優位候補。後の動作検査は対H4 4敗で、安定性を追加診断する。H4保持 |
| 公式評価環境での完走 | 未確認。Kaggle検査成功と区別する |
| 投稿可否・残枠・最終規約 | ログインしたSIGNATE投稿画面は未確認。未投稿 |
| 創意工夫レポート | 意思決定・実験記録はあるが、提出用最終レポートの完成・提出確認は未実施 |

提出用ZIPへ環境アーカイブ（3.34GB）を加えない。候補は上記4.54MBのZIP単体。
公式評価結果を得たら使用ZIPのhashと結果をsubmissions/log.mdに追記する。

公開情報は2026-09-24に確認した。
[主催者の第5回案内](https://www.mod.go.jp/atla/kousouken/aichall_the5th.html)は
開催期間2026/8/28〜12/4、レーティングとレポートを組み合わせる評価方式を掲載している。
案内からの[SIGNATE公式キャンペーン](https://service.signate.jp/campaign/aircombat-challenge-2026)は
今回の閲覧ツールで取得できなかった。したがって投稿ボタンの開放・アカウントの残枠・
最新の細則まで確認済みとは扱わない。アカウント操作や外部投稿は実施していない。
