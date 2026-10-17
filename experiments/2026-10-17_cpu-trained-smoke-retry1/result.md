# 学習後CPU疎通18戦：梱包情報修正

元attempt271はハッシュ照合先checkpoint.jsonをC0のまま残した実行器の不備でAが戦闘前停止。
[失敗原票と修正の事前固定](../2026-10-17_cpu-trained-smoke/result.md)を保持し、失敗をpending/成功へ変えない。
C0の部分完走1戦は完全な同CPU3者組ではなく、この18戦へ流用しない。
実装修正前33608ec7。追加18戦と旧部分完走1戦で累計完走上限19戦、全て性能加算0。

修正は確定重みmodel.pthと、そのSHA等を記したcheckpoint.jsonの対応付け。
元提出factoryのハッシュ検査を残し、Agent/Policy/NN/設定ファイルはC0と同一bytes。
C0/A/B × H4/元提出L50/BenchMark × 赤青、事前カードseed26101801/順序/重みSHA/制限は不変。
A Learner-25/13,929更新、B Learner-26/13,125更新を証明書と270全回収監査へbinding。
固定L50相手は元提出CpuPolicyであり、学習adapterや追加samplingを掛けない。

最初H4赤のC0→A→Bの3戦を同CPUで完走・全API回収・独立監査後だけ残15戦を6/6/3の3Notebookへ。
各4時間/最大6戦、1戦1800秒wall、cold込み3秒/RSS7.5GiB/warmupなし。
226 v1 CPU runtime＋270 v1重み＋新版Dataset v1、固定image/CPU4/Private/Internet Off。
旧adapter出力16,089,776 bytesと271原票6,863,054 bytesを差し引いてCPU総2GiB以内。

実提出getUserPolicyをnative部分だけstubにした回帰検査を追加し、A/Bの正しい照合情報は通過・旧SHA残留は拒否。
回収inventoryの同名ファイル除外も修正し、nested run/inventory.jsonを含む全API出力名を照合する。
軽量9群合格、ローカルML/native読込み0。native互換性は実行回収後に判定する。
同セッションで30秒監視・終了即全回収・独立監査。探索270/追試660や投稿には自動進行しない。
最新正本はwatch_state.jsonとjob*/recovery_report.json・audit.json。

2026-10-17 22:13 JST defence-ai272 v1/kernel139234815 running、実4セル/CPU/offline/InputをGET照合。監視89518/caffeinate89519。

272の最初3戦は全回収・独立監査合格。cold/診断込み最大1.468335515秒、RSS最大921,976,832 bytes。273/274/275各v1へ残6/6/3戦を起動、3/18確定・15戦を監視/回収中。

274は固定L50青3戦が完走後、C0のRed側初回の保守値4.389191750秒で不通過。公式応答は最大1.115260628秒だが診断込みの3秒以内を未認定。全原票は回収・監査済み。BM赤3戦は未開始のまま、既起動273を監視・回収し新規起動を止める。次の分解計時は別dirに準備、native未実測。

最終：15戦完走/12戦合格/固定L50青3戦は保守時間で不通過/BM赤3戦未着手。全起動分を回収・最新API/独立原票監査済み。監視/実行中/回収待ち0。詳細は[最終結果](../2026-10-17_cpu-trained-smoke-recovery/result.md)。
