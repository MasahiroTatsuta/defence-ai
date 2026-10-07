# EP2の193〜195を回収、検査器停止で後続未開始

2026-10-07 22:58:40 JST GETで193/194 v1 complete・195 v1 error。6試合は完走・対戦エラー0、指定Python3.10で全4,922 NN/原票/同CPU対を検査。195は対戦後のNotebook側3.12の加算算法差により独立検査器が停止、正式受入4/24・性能0/160、元error/summary/error1/原本/lockを保持。全414原本/559消費源SHA照合成功。20:12:18 JSTに新規開始を止め他系統回収済み、両PID終了・実行中0、196〜224全29名未開始。旧予定224まで自動で進行中ではない。追加Save/POST・Macの常時稼働は不要。修正/再開は未着手。
[回収・原因・全原票検査](../2026-10-07_ep2-recovery/result.md) / [次のPython3.10統一と段階再開](../2026-10-07_ep2-recovery/next_steps.md)。

以下は開始時の履歴。

# EP2最初の同CPU診断1対を開始

2026-10-07 19:41:56 JSTのGETで [defence-ai193](https://www.kaggle.com/code/masahirotatsuta/defence-ai193) v1/kernel137472608はrunning。実装01e9407を保存してから新slugへPOST一度。Input4 v2/11 v1/173 v1、CPU・Private・offline・TPU Off、固定imageと保存4セルSHAの一致を確認した。全193〜224 slug不存在を完全所有一覧で確認、診断用173〜176 v1もcomplete・元コード/image/設定一致。旧102をInputに加えていない。

監視PID 91176、caffeinate PID 91177の生存確認済み。証拠はwatcher_start.json、source_status/preflight_summary.json、job01/launch/launch_report.json・live_check.json・latest-status.json（gitignore対象）。最初はseed26100610・Blue・BenchMarkの新A_reference→EP2_readonlyを同Notebook/CPUで実行する。元のsingle_closing_original/target0/元ゲート失敗の3確認点を使う。

診断0/24・性能0/160を独立検査済み。2試合のNotebookが実行中、残り182試合は未開始。runningだけでInputマウント成功・対戦完走・NN無影響とは扱わず、原票回収で確認する。最初1対の厳密一致と全原票合格後だけ残り5対、全読取り12合格後に最初実動作1対、その原票合格後だけ残り5対、全診断24/観測8分類の原票合格後だけ性能160へ進む。死亡分類は未観測のためfixture/runtime no-override guardを用い、実測例を偽造しない。

最大2系統で開始・GET回収・独立原票検査を自動継続。異常・欠損・NaN・制限超過で新規停止、他の実行中系統を回収する。次の開始前に前提原票を再検査する。CPU再抽選/POST再送/NN不一致の許容差追加なし。全ゲート合格時の予定最終224 v1、手動Save/POST追加不要。正式no_candidate_selected、Agent/L50/ZIPと旧124/129/151 error/原本/lockを保持。

[実装・固定計画・軽量検査9群/4,789保存NN](result.md)。実EP2の動作・cold startの3秒/7.5GiB制約・強さ/独立追試/最終提出は未確認。Macの電源・通信・蓋を開いた状態を維持する。次はその時点の完了分を原票から回収・検査し、診断通過と後続進行を確認する。
