# O1疎通再検査と全工程予算再設計（2026-10-29 JST確定）

完走済みCtrain/O1各4試合・32更新（464v1）の原票を固定し、467v1で両群の
実sampled/終局/padding固定batch検査と独立CPU検査をすべて通過した。
新たな学習試合は再検査で追加していない。464 Notebookのerror状態は変更していない。
全試合の完走/初期一致/optimizer・replay fresh/同一学習GPU/全32更新監査は原票から再確認し、
両群の固定batchは同じ再検査GPUで元損失・勾配・clip・Adam更新を完全一致比較した。
学習GPUと再検査GPUのUUIDは別々に`accepted_validation.json`へ記録した。
疎通合格は性能改善・モデル採用の証拠にはしない。

## 今回修正した検査器と予算

- policyの正当なmasked -infを、結果全体の有限検査で拒否していた。
  厳密なモデルの有効選択肢検査を維持し、負の無限大の例外をpolicyだけへ限定。
  NaN/+inf、損失・勾配・target・重み・optimizer等の非有限値は引き続き拒否。
- critic TD / actor UPGOの4回呼出しを2回固定と仮定していた。
  凍結compute_lossの実AST分岐に合わせ、critic/actor/priorityの役割とmodeを照合。
  return target/advantageは該当する全呼出し位置で完全一致を要求する。
- 終局batchが生成時の全momentを使い、実ReplayBufferのignore_noactionフィルタを省いていた。
  死後Noneを含むwindowでは、実観測のenemy_2dとspace由来のゼロ観測の辞書構造が不一致になった。
  実ReplayBufferと同じ式でplayerがturnにいるmomentだけを残し、観測値は補完・正規化しない。
  最初のplayerという選択、元生成原票とSHA、outcomeを保ち、対応する元step番号を記録する。
  O1の対象replay長は150/155/100/211、Ctrainは198/216/315/202。
- 各不具合の失敗版は原票を保持して独立回収・GPU精算。失敗/途中試合を受理8戦へ加算しない。
  460/462の片側4戦を含む旧不完全なpairは、今回受理する8戦へ混ぜない。

本学習の実学習各10800秒、各arm全実行上限11220秒、環境検査300秒、最終検査/排出600秒を維持。
付帯処理100秒、構築上限900秒、サービス終了60秒を含む本学習予約24400秒へ再設計。
構築/準備が遅れた場合は開始前に失敗し、3h短縮で通過させない。
疎通再実行の2400/1950秒予約は実測を根拠に段階別に固定し、原票を残した。
最後は8戦を再生成せず、900秒の検査専用GPU枠で完走pairを再検査した。
再検査の上限は入力30/構築540/環境60/両群fixed batch120/CPU再ロード90/終了60秒。
処理内容を省かず、時間超過時は不合格とする。

## Inputと保持

失敗保存版464を直接Inputに指定するとKaggleが参照を除外することを465で検出。
このCPU失敗版も全回収・原票精算し、GPUは起動しなかった。
保存データを49,159,333bytesのlossless archiveにし、非公開Dataset
`masahirotatsuta/o1-completed-pair-20261028` v1へ格納。
106memberの新Source466でarchive SHA/CRCと全元出力のbytes/SHAを照合し、GPU467でも再照合した。
元データはread-onlyのまま、作業側コピーで診断結果だけを再生成。
旧診断結果・ログはoriginal_名でも残し、原Notebook/全8戦/重み/時計/seedは改変しない。
checkpointの絶対パス束縛を保つため、再検査の作業OUT名を元保存名にそろえた。

local archiveとremote Datasetの計98,318,666bytesはGPU再試行保持枠1GiBへ加算し、
protocol metadataに混ぜない。共有参照の重複を避ける一方、実際のlocal/remote複製は両方計上する。
全回収・独立精算済み試行だけ保持枠を全原票/全inventoryの実サイズで精算し、
未精算/実行中/準備中は最大出力枠とinventory予備4MiBで予約する。
原票削除やCOW節約の控除は行わない。

長時間CPU比較の付帯記録を残すため、metadata予約64→128MiBへ増やし、
全工程保守予約は9,781,750,538bytes（9.109965GiB）/承認10GiBに更新。
GPU上限8h、CPU探索24h/独立追試48h、30資源診断・240探索・540独立追試・実ZIP7戦は維持。
旧5GiB実験・10/27の元承認票/元予算票は上書きしない。

## 確定した検査・使用量

467v1はcomplete、Source466と合わせて349原票57,680,666bytesを独立全SHA監査。
全32更新・4rolloutの開始時計を両群で照合、公式S/U/teacherを再計算し、
全8episode原本・moment block・有限重み・strict CPUロード・checkpoint選択を検査した。
両群とも全3固定batch/密報酬系不変/actor係数1/value advantageの意図した変化に合格。
採用に使う性能標本への加算は0。

GPU再検査使用535.592秒、失敗を含む全GPU累計4002.933秒。
本学習24400秒を予約して合計28402.933秒/28800秒、余裕397.067秒。
実行中/未精算lease/API予約0を確認して疎通段階の全監視/SSE/無応答検出/caffeinateを終了。
その後、ユーザーの就寝中指示により本学習〜選択ZIPまでの継続が承認された。
次の正本は`../2026-10-29_o1-main/`。再検査専用builderを本学習に流用せず、
通常run_nativeを呼ぶ4セルで、fresh R0からCtrain/O1各3hを実行する。
CPU30資源診断→3者の固定探索/独立追試→採否→選択ZIPを維持し、不通過ならR0を選択する。
