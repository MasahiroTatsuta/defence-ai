# 学習後CPU疎通18戦

ユーザー依頼「CPU疎通18戦の準備・実行・回収」。変更前保存 d39b1424。
凍結計画 ead37ab のT1 trained_weight_diagnostic 18カード・seed26101801をそのまま使用する。
C0/A/B × H4/元提出L50/BenchMark × 赤青。性能標本へ加算せず、候補採用や投稿は行わない。

GPU270 v1の全回収・独立監査済み候補証明書にCPU実装をbinding。
A Learner-25（13,929更新）/B Learner-26（13,125更新）は固定し、得点を見て変更しない。
元C0パッケージのmodel.pthだけ交換し、設定/NN/Policy/旧checkpoint.jsonは元のbytesを保持する。
固定L50相手は元提出CpuPolicyを別packageで呼び、学習相手adapterを掛けない。

最初はH4/赤のC0→A→Bを同CPU/fresh processで3戦。
API全原票回収＋独立監査後だけ、残15戦を6/6/3の3Notebookへ進める。
各Notebook4時間/最大6試合、1試合1800秒wall、cold込み3秒/RSS7.5GiB、warmupなし。
固定226 v1 CPU runtime＋新版Dataset v1＋270 v1重み、Private/Internet Off/CPU。
既存T1 CPU出力16,089,776 bytesを差し引いて2GiBの出力枠を4分割、ローカル空き10GiBを残す。

通常検査と独立stdlib監査で、実4セル/環境/wheel/全SHA/Policyのcold回数/有効logit/hidden/
両側全行動時間と追加診断費用/RSS/原スコア/同CPU/初期物理と公開RNGを照合する。
C++内部RNGの直接取得や別のnative実行の再現性は保証しない。
315テンソルのstrict CPU load/有限値/全キー型形状は270の検査済み証明書で拘束する。

軽量7群合格。stdlib/stubのみ、ローカルnative/ML読込み0。
2026-10-17 21:52 JST defence-ai271 v1/kernel139232081 running。実4セル/CPU/オフライン/固定InputをGET照合。実行後はjob*/execution.json・watch_state.json・recovery_report.json・audit.jsonを正本とする。
同じセッションで連続監視・全回収する。探索270戦/独立追試660戦へは自動進行しない。

## 271の失敗と修正

271 v1はAのgetUserPolicyハッシュ検査で戦闘開始前に停止。model.pthだけ差し替え、
照合先checkpoint.jsonのSHAをC0のまま残した梱包処理の不備だった。
C0部分1戦は完走・原票制限検査合格だが、完全な3者組ではなく予定18戦へ流用しない。
Aは行動0回/環境reset前に失敗、Bと残15戦は未起動。失敗カードをpendingへ戻さない。
API全82出力＋5原本＝87 rawファイルを回収、inventoryは別。失敗・lock・全原票を保持。

新attemptの修正再診断をrepair_preregistration.jsonへ事前記録した。
A/Bのcheckpoint.jsonも確定証明書に対応させ、Policy/NN/設定/重み/seed/制限は不変。
得点による再試行ではなく実行器の修正であり、旧計画の18完走を遡って書き換えない。
追加18診断により実際の累計完走上限は部分C0込み19戦となる。性能加算は全て0。
正本は次の2026-10-17_cpu-trained-smoke-retry1へ移す。
