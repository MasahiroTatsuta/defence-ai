# EP2修正版の開始・最新確認

2026-10-07 23:33:54 JSTの独立GETで[defence-ai196](https://www.kaggle.com/code/masahirotatsuta/defence-ai196) v1/kernel137498333はrunning。変更前3b654af、修正版0562934の保存後に新slugへPOST一度。実保存4セルSHA・固定image・CPU・Private・offline・TPU Off・Input4 v2/11 v1/174 v1の一致を確認した。

開始前に全196〜225の30名不存在を完全所有一覧でGET確認。Input4 v2/11 v1と正常アンカー173〜176 v1 complete、参照の実コード/image/設定一致。旧195 Outputや102はInputに追加しない。

campaign_id: `64eba1730af1e6917302dce49169a7063fc8da33be7e4efddcbf07807f5793dc`。execution_id: `e5edc988889574ffeb7879f998d9b14e29d54a1e540ae57c40c0224748048a00`。証拠はsource_status/preflight_summary.json、watcher_start.json、job01/launch/launch_report.json・live_check.json・latest-status.json（gitignore対象）。

監視PID 94550、caffeinate PID 94551の生存を確認。最初196だけを単独実行している。seed26100611・Blue・BenchMark・通常A_reference→EP2_readonlyを同Notebook/CPUで対戦し、元174の411秒BlueF1入力SHAと全原票を照合する。195と同条件の再実行は検査器修正の確認であり、CPUを引き直す目的ではない。

## 現在の受入と後続

正式継承4/24、新規原票合格0/20、性能0/160、not_evaluable・no_candidate_selected。新規2試合のNotebookが実行中、残18診断＋160比較は未開始。最初の実マウント・対戦・固定3.10検査の完走は原票回収後に判定する。実動作・改善・提出互換性・独立追試は未確認。

196の2戦/同CPU対/元A/固定入力/NN/物理/時間/メモリ/検査実行版の全原票合格後だけ197〜199の残読取り6戦へ、読取り12正式診断後200の最初動作1対単独、合格後201〜205、正式24診断/観測8分類/死亡fixture/runtime guard後だけ206〜225の元160比較へ進む。各段階最初1対単独・最大2系統、新開始前に前提原票を再検査する。失敗時は新規停止・他系統回収、通信再開は同保存版GETのみ。全段階合格時の予定最終225 v1。独立追試26100730〜49は未開始、自動採用なし。

旧193/194 complete・195 error/失敗1/原本414件/POST lockとAgent/L50/ZIPは変更していない。正式4戦は全原票再検査後に継承し、195の2戦を正式診断/性能へ加えていない。軽量・保存原票10群合格、6保存Aの全4,789 NN、保存193〜195の6戦・全4,922 NN/2,461判断の算術資料、3.12ホストから実wrapper→3.10試合/対検査一致と直接import拒否、回収器の順序・要求・応答拘束を確認した。ローカルの実ASRC/Ray/torch/pickle実行はない。[修正と検査範囲](result.md)。

追加のSave Version/手動POSTは不要。監視終了・失敗時の他系統回収までMacの電源・ネットワークを維持し、蓋を開いておく。進捗はREADMEのcontroller.py --statusで確認、新規開始だけ止める場合は--stop-newを使う。
