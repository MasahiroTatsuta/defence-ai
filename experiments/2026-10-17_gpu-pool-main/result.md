# GPU本学習Notebookと長時間実行条件（2026-10-17）

**2026-10-17更新：270 v1の新疎通8＋本学習220戦を全回収・独立照合合格。**
回収器2件の誤判定を別dirで補正、学習条件と原本は保持。確定A/B重み・全検証は
[最新結果](../2026-10-17_gpu-main-recovery/result.md)を優先。監視/実行中/回収待ち0、次はCPU18疎通。
以下の「未実行」「起動中」は準備・実行時の履歴。

**実装・ローカル軽量検査まで完了。今回Kaggle起動/新規学習/性能評価/提出は0。**
変更前は`a12b203f`。前回269の成功原本とreleaseは保持し、この別ディレクトリだけを変更した。
次は下記Notebookのlive事前検査→起動→同セッションで連続監視→全回収・独立検査。
起動だけでターンを終了しない。現在は新たな監視プロセス・実行中・回収待ちなし。

## 作成物と目的

[gpu_pool_main.ipynb](../../kaggle_nb/notebooks/gpu_pool_main.ipynb)は4セル。
Inputは新版Dataset v1と、264/265/269各v1のOutput。
CPU adapter4戦と269のGPU8戦の回収合格票、Input全bytesを照合する。
固定GPU image/単一T4・全9wheel由来bytes・Python3.10/torch2.7.0/Ray2.46.0・C0全315テンソルを実Kaggleで要求する。

新しいランチャー自身のA4+B4疎通と数値故障注入10件/有効logit境界3件を先に行う。
実Torch/ModelWrapperと実Worker.load_weightの-1/0/正ID新規・キャッシュの4ケースも検査する
（この4ケースのRay RPCは代替で、正IDの実Ray通信/1000試合後のpopulation実測とは区別する）。
新疎通が合格し、両群を最後まで実行できる残り時間がある場合だけ、C0からfresh processでA→B各3時間へ進む。
疎通の重み/optimizer/replayは引き継がない。両群は同じT4 UUIDを要求する。

元L50のNN/Agent/報酬R0、batch4・replay64/20000など全train_args、相手分布とseedは
[事前計画](../2026-10-16_pool-and-training-plan/plan.md)のまま。
本実装は時刻・監査・保存・終了制御の変更で、NR1/LI1や新しい報酬を混ぜない。

## 長時間条件

- 各群のready完了直後を共通barrierとし、そこから10800秒。
  新しいrollout要求とoptimizer stepの開始時刻を全件保存し、期限後の開始を拒否する。
  開始済みの処理の終了は期限後になり得るが、候補は期限内に原子的保存が完了した重みだけ。
- 終了待ちは300秒以内。親watchdogは実clock.jsonから期限を更新し、所有するRay子孫を追跡する。
  readyは親から120秒上限へ厳格化し、学習の3時間へ混ぜない。超過時は不合格で、時間を延ばさない。
- 期限後のfeed_episodesは回収/原票/replay登録を続け、追加の重みpublish要求を止める。
  要求直後に期限を越え、Trainerが新snapshotを生成しなかった境界も待ち続けずに抜ける。
  期限直前のbatchで実更新0の場合の0除算・未更新snapshotのpublishも避ける。
- 各群で16完走/1000保存更新/3保存epoch以上、相手・赤青の出現、有限値/変更/strict CPU loadを要求する。
  終了時の累計更新だけが1000でも、選ばれた保存重みが不足すれば不合格。
- 最大更新番号の期限内checkpointを機械的に選び、両群・共通初期配置の検査後にcandidate_pair.jsonへ一括固定する。
  得点を用いたcheckpoint選択や、CPUの勝敗を見た差替えはしない。

GPU累計8時間の時計をリセットしない。前回の使用2982.731秒を差し引き、
次Notebookのサーバー上限は25817秒（7時間10分17秒）、セル内はさらに60秒を保存用に残す。
新疎通も前回合格の756.094229596秒と旧失敗のbarrier後4.936547009秒を30分枠から引き、残り1038秒。
旧266のbarrier未到達は準備時間で、GPU累計使用には含まれる。
開始前にlive quotaの使用量/予約0/更新周期を照合し、使用量が変わっていたらPOST前に再計算する。
不足時に本学習時間や評価条件を短くして成功扱いにしない。

## 保存と回収

[storage_policy.json](storage_policy.json)を実行前に固定。
出力上限1GiB・故障用64MiBを残し、容量不足時は停止する。
初期/最終/直近3と最後の期限内重みを保持し、全checkpointのJSON/更新番号/SHAは残す。
activeな過去相手のweight poolと故障束は削除しない。故障後のcheckpoint pruningは止める。

rolloutは全blockを生成時に元adapterで監査し、blockのSHA/bytes/step数/監査コードSHAを保存する。
各群の先頭4/末尾2完走・進行中・失敗のtensor blobを保持し、その他のtensor cacheだけを原子的receipt保存後に縮小する。
試合別JSON/原票/得点・発行/更新/重みの台帳・ログ・故障束は保持する。
残存blobはKaggle検証器で再展開して再監査する。
**prune済みtensor blobは回収後に独立再展開できず、固定ソースの生成時監査票とハッシュによる検査となる。**
モデルの計算/replay内容は変更せず、Outputへのキャッシュ保存だけを縮小する。

回収器はAPI一覧の全ファイルと実保存版・4セル・Input・環境・全SHAを照合する。
元Notebook payloadからHandyRLの4変更を独立再生成し、実際の変更後bytesと照合する。
提出由来18ファイル、実発行順・seed/陣営・共通初期物理・CPU actor・replay除外・時計・両候補証明を再検査する。
Mac側ではtorch/NumPy/Ray/native/pickleを読み込まない。

## 検証と残る確認

[verification.json](verification.json)は**25群合格**。
実4セル（Input/ZIP展開を含む）のstdlib/stub実行、実HandyRL AST patch、時計境界と終了待ち、
保存1000更新/3epoch境界・期限後checkpointの除外・最後のeligible保持、
故障時の保存保持・cache欠損/receipt改変拒否、親watchdog、累計予算、実patch独立再生成を検査した。
ローカルのML/native import・重みロード・Ray起動は0。

本コードによる新疎通と3時間到達/長時間drain/容量推移/学習後重みのnative確認は未実施。
269の8戦は前版の成功証拠であり、今回コードのnative成功へ流用しない。
強さの確認・CPU18疎通/270探索/660追試・最終ZIP7戦はその後の条件付き工程。
現在のH4/L50提出ZIP・両選択は保持する。

## 実行入口

`build_notebooks.py`→`verify_local.py`→ソース/Notebook/binding/検査票をコミット済みにする。
同セッションで`launch.py preflight`→execution.jsonをコミット→`launch.py push`（一度のみ）→`watch.py`。
POST前に実image/Input v1/残量/空き容量を確認し、新しいslugを所有一覧から割り当てる。
起動後は30秒GET監視・全回収・独立監査まで続け、失敗は原本とlockを保持して同条件修正する。
今回preflight/POSTは実行しておらず、slug未割当。

## 起動記録（2026-10-17T05:48:58.587311+00:00）

ユーザーの明示指示でdefence-ai270 v1/kernel139168388を起動。実装ffec3e07、実行固定51ac5084。
実4セル/image/T4/Input/Private/Internet設定をGET照合、running。GPU live使用2982.731秒/予約0から起動。
監視44877/caffeinate44878とCodexの同セッション監視を開始。現在検証済み0・native本学習未回収・性能0。
上記の「今回未起動」は準備時点の履歴。最新状態はwatch_state.json/job01内の全回収票を優先する。
