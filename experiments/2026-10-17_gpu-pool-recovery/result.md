# GPU学習ランチャー接続・疎通の全回収結果（2026-10-17）

修正後のdefence-ai269 v1/kernel139151371は正常終了し、GPU生成→学習4機のreplay→GPU更新→原子的保存→strict CPU再読込みまで合格。
A/B各4戦・各32更新、各epoch1、各replay16件/固定相手の混入0。合計8戦・64更新。
AはInitial赤青/最新自己コピー赤青、BはH4赤青/元提出FrozenL50赤青。
中央seed26101900〜26101903と4初期シナリオの実pos/velが両群で厳密一致した。
同じT4 UUIDで順次実行し、各群のNN315テンソルはC0と同値から開始、optimizer/replayはfresh。
CPU actor2本はGPU不可/torch1thread。NN/報酬R0/元提出18ファイルを維持した。

Notebook全体1,629.273971秒（27分9秒）、数値自己検査＋両群の疎通756.094230秒（12分36秒）。
学習barrier後はA297.032002秒/B374.102911秒。
10数値故障注入・正常更新の厳密一致・合法maskの-inf許可と有効logitの異常3種拒否に合格。
両重みの全キー/shape/dtype/有限値/初期重みからの更新/strict CPUロードを実Kaggleで確認。
疎通重みは強さの根拠や提出候補に使わない。性能標本追加0・本学習0・投稿0。

全472原本/51,663,489 bytesを回収し、実4セル/カーネル/保存版/固定image/T4/Private/Internet/Input版/全SHAを照合。
独立stdlib監査で元payloadから実HandyRL4ファイルのpatchを再現し、元提出18ファイル・設定差・生成順・初期物理状態・全出力を再照合した。
ローカルでASRC/torch/Ray/NumPy/重みをロードしていない。

成功版の正本は `../2026-10-17_gpu-pool-launcher-retry3/`、全回収は同dirのjob01/recovery_report.json。
独立監査はaudit.json。初回266とretry1/267、retry2/268の失敗全原本とPOST lockは保存済み。
266のactor別Factory登録漏れ、267のnljson算術、268のstatic native worker番号とPython属性の差を修正した。
成功版の実記録でもnative_worker=-1/Python worker=2,3を確認し、中央seed優先分岐による一致を確認。

## 後続コードと未実測の範囲

`../2026-10-17_gpu-pool-launcher-release/` は成功版を保存した後の準備版。
元Workerがid0へtuple・正の過去IDへModelWrapperを保持する契約に合わせ、正IDの監査ログを修正。
また4試合完了が先行した場合、32更新を期限内で待ってから終了するようにした。
実WorkerのAST・実記録関数の3種類のキャッシュ・実終了ハンドラの更新待ち/期限/本学習分岐を含む軽量11群合格。
この2変更はCPU/GPUのNN・行動・報酬・相手生成を変えない。release版の外部POST/GPU再実行は0。
実GPU8戦の根拠は上記retry3であり、release版の正の過去ID・更新待ち分岐を実GPUで踏んだと扱わない。

次はrelease版を基に、全API回収gateを固定した本学習Notebook/実行bindingを作成する。
同じT4でA/B各3h・終了後300秒drain・1GiB出力上限・最後の期限内atomic checkpointの選択を固定し、長時間条件を実測する。
本学習Notebookは今回未作成で、CLIのmain経路は存在するが3h到達/長時間drain/正の過去コピーIDのnative実測は未完了。
本学習の両候補を固定した後に、別途事前計画のC0/A/B CPU比較へ進む。現在の提出H4/L50と2選択は維持。

監視40949/caffeinate40950と旧3版の両PIDは全て終了確認。実行中/回収待ち0。
終了後quotaはGPU使用2,982.731秒/予約0秒。Macの常時稼働は不要。
