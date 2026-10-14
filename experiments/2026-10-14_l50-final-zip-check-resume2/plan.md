# L50 ZIP最終検査：Probeの不要な依存を除いて再開

247 v1はProbe自身のruntime.save importがpsutilを読み込み、対戦前停止。旧原票/失敗/lockを保持。Probeはstdlib JSON/Pathで保存し、全Probeを模擬環境で実行して標準ライブラリだけの依存を確認する。同じZIP/重み/4カード/seed26101401/制限、248最初1戦→全原票合格後249残3戦。

# L50 ZIP最終検査：検査器の参照修正と再開

旧246 v1はProbe呼出し名が欠損して対戦前停止。旧原票/失敗/POST lockを保持し、検査器のファイル名だけ修正。同じZIP/重み/4カード/seed26101401/環境/制限、247最初1戦→合格後248残3戦。外部helper呼出し名を埋込みhelper一覧へ照合する軽量検査を追加する。

# L50提出ZIPの整備と最終オフライン検査

ユーザーの2026-10-14依頼により、既存L50の固定重み・設定を保ち、239/新版300戦で検査済みの初回短縮2ファイルだけを提出ZIPへ反映する。H4維持・L50は追加比較候補、性能追加0、実投稿なし。

変更前commit e0025eb。旧learner50_20260923_candidate.zipは保存。新learner50_20261014_candidate.zipは旧12ファイルの__init__.pyをcandidate_agent.pyと同bytesへ置換しstatic_mask.pyを追加する13ファイルflat。model.pth/config/NN/乱数/warmup/行動テーブルを変更しない。Desktopにも同bytesコピー。

指定torch2.7.0公開ソースの内部mask関数ASTと固定runtimeの検査済みASTを標準ライブラリで照合する。実サーバーのwheelに独自変更がある場合は未保証で、fail-closedを緩めない。

実ZIPを固定Notebookへ持込み、展開先FinalL50だけをmyagentとして読む。4関数は別cold processで呼出し、モデルstep/warmupなし。対戦は各別cold process。

固定Input226 v1/新版Dataset v1・固定image・CPU4/Private/Internet Off、Python3.10/指定ライブラリ、初回込み3秒/7.5 GiB。旧参照runtimeは再ダウンロードせずInput参照。

新seed26101401を使用。246 v1でL50対BenchMark Red 1戦→全原票/ZIP/Probe/Scope/actualPolicy合格後だけ247 v1へ残3戦（BM Blue/H4 Red/Blue）。slug不存在は完全所有一覧と既知privateの可視性でPOST直前照合。各POST一度・受理不明は再送禁止。最大1並列、監視4時間、異常で新規停止し既存出力をGET回収、原本/失敗/lockを保持。

ZIP/全内部SHA/重み・実model strictロード/4関数・actualPolicyとTorch AST/Scope実呼出し復元・初回3秒/7.5 GiB/CPU4・全原票/得点/Hitイベント・保存版/image/Input/4セル/offlineを検査。全4合格で最終ZIP offline確認済みと記録。4戦勝敗は性能採否に使わない。実SIGNATE投稿/サーバー受理/順位は未確認のまま。

生成形式はZIP_STORED/固定timestamp/属性/ソート順とし、Notebook内で旧固定ZIPと候補2ファイルから同一bytesを再現・全ZIP SHAで照合する。重みのbase64をGit管理Notebookへ埋め込まない。初回DEFLATED草稿は未実行のままdraft_deflated.zipへ保管し、公式候補から外した。
