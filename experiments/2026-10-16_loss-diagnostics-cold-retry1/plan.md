# 未開始の初回1対を配置修正後に実行・回収

250の失敗原本41ファイルを回収・独立確認しf6a0066に記録した後の修正再開。
元campaign/Notebook/原本/POST lockは保持する。
準備セルのSubmissionAgent展開と、それを検出する回帰検査だけを変更。
通常/記録worker・NN/重み・shadow・seed26101501・2カード・CPU4/3秒/7.5GiBは不変。
Input226 v1/新版Dataset v1の状態・実版、固定image/Private/offlineをAPIで再確認。
未使用slug defence-ai251 v1、対象retry1のjob01だけ。後続を自動起動しない。

CPU5本並列可能という報告は引き続き記録するが、この対は同じNotebook内で順次実行する。
POST一度、受理不明でも再送なし。GETで実保存コードと設定を確認し、終了後に全原本を回収・独立照合する。
元版のprefix開始は0件。今回も性能標本は0で、CPU/seedによる結果選別をしない。
