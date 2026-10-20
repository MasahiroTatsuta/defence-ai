# R0/R1本学習の接続・実行条件確認

## 起動後の状態（2026-10-20、失敗・全回収済み）

292 v1はセル1の`prior_input` importで失敗した。全113出力＋API5＝118原本/5,929,706 bytesを回収し、全SHA・内側111件・準備107ソース・保存実コード/metadata・失敗理由を独立照合した（[失敗監査票](failure_audit.json)）。本学習/疎通開始/完走/更新はいずれも0。原本/POST lockを保持し、旧監視/SSE/無応答検出/caffeinateは全終了。親テストのsys.pathに隠れた参照不足を、新dirの[修正版](../2026-10-20_reward-r1-main-retry1/result.md)でOUT追加と隔離Python回帰により修正する。学習式/固定条件を変えず、GPU失敗消費24秒も累計へ含める。

ユーザーの「R0/R1本学習の起動・全回収」によりlive再確認・再build・軽量23件合格後、ef4a084bでソースを保存し、a90f6d2fで実行を固定した。2026-10-20 03:24 UTCにdefence-ai292 v1（kernel139730700）を一度だけPOSTし、保存実4セル/Private/T4/Internet/image/Input一致を確認した。30秒GET・保存版SSE・300秒無応答検出・Macスリープ防止で終端/全回収まで継続する。最新は[監視状態](watch_state.json)・[SSE状態](live/state.json)・[無応答検出](response_watch/state.json)。APIのrunningのみで実開始・疎通成功・本学習成功とは認定しない。性能評価/投稿は範囲外。

03:29 UTCに新ログ0のまま300秒無応答を検出し、[再アップロード要求](response_watch/retry_request.json)と検出時snapshotを保存した。live照合で292がrunningのまま未確定GPU予算を保持しているため、既定の本学習二重起動防止により再POSTを保留した（[判定原票](response_watch/retry_gate/decision.json)）。既存292の監視・終端回収を続け、終端後に残予算から同条件再実行の可否を確認する。各3hや累計8hを緩めず、手動停止の再指示待ちへ切り替えない。

以下は起動前の接続・条件確認の記録。

2026-10-20。起動前の接続を実装し、Kaggleの読み取り確認を完了した。本学習・新GPU疎通・CPU性能評価・投稿は未開始、POST0、実行版未割当。新Notebookでの本学習native検証は未実施であり、軽量検査の合格を本学習の完走保証とはしない。

| 条件 | R0 | R1 |
|---|---|---|
| 方策advantage | A_value + A_return | A_value |
| 初期状態 | C0、fresh optimizer/replay | 同じ |
| GPU・順序 | 同じ単一T4 UUID、先行 | 同じUUID、後行 |
| 学習時計 | ready barrierから10800秒 | 同じ |
| 相手 | 固定H4/固定C0×赤青4周期、内部arm B | 同じ |
| scenario/replay seed | 26120000〜26122047 / 26124001 | 同じ |
| 完了・保存境界 | 各16完走、期限内保存1000更新以上・3epoch以上 | 同じ |
| checkpoint選択 | 期限までにatomic保存完了した最大更新、同数なら最大epoch | 同じ |

両Critic/TD-UPGO/entropy/Adam/clip/priority/観測/行動/報酬と、実GPU検査済みのtrain.py/ReplayBuffer.pyのbyteを維持する。R1でもreturn Criticと優先replayへの密報酬の影響は残る。許容する群間設定差は係数と出力先のみ。疎通の重みから再開せず、本学習はC0から別process/Rayで開始する。

## 接続した流れ

1. 270 v1からSHA固定C0重みを復元し、全回収合格済み291 v1のInputを内側inventory/全ファイルSHAで照合する。
2. 291で検証済みの環境構築、GPU固定batch検査器・構築前モデル設定、各4戦/32更新と各NaN等故障検査を継承し、新8疎通を最大1800秒の枠で完了させる。CPU検査合格後だけ本学習へ進む。疎通seed26111000〜03/replay26115001は本学習と区別する。
3. R0→R1を各3h。最初の群の完走/保存更新・epoch/同UUIDが境界未満なら、次の3hを起動しない。
4. 終了報告を最後のfeedと同じmutexで同期し、mainでも最大20秒で4×完走数のreplayを要求する。16試合なら64件を待ち、欠損/過剰を合格へ変換しない。
5. Kaggle指定CPU環境で選択した重みの全tensorの有限値/更新/構造・厳密CPU load、残存replayの再展開を検査する。最初4/最後2のreplayは必須、間の削除済みtensorは生成時監査と固定prune受領票に限定して確認する。全blobを後から再展開できたとは主張しない。
6. 両群検査後に候補2本をスコアなしで一括bindし、保存実4セル/Input/image/全出力/API原本/ソース107件/時計/seed・相手・陣営/候補・prune台帳をstdlib独立監査へ接続した。

## 予算とlive確認

live確認UTC: 2026-10-20T00:48:38.865678+00:00。GPU予約0、残22.134h。270/291 v1とGPU image参照7 v2はcomplete、InputはPrivate、新版Dataset v1はready。過去R1の5実行はすべてterminal。ローカル空き29.95GiB、回収用の12GiB条件を満たす。

R1最初の起動前GPU使用25831.145秒から、live使用28318.865秒までの2487.720秒を失敗・疎通分として控除する。累計上限28800秒を維持し、新Notebook上限は**26312秒（7時間18分32秒）**。最後の60秒を確保し、新疎通1800秒と両3h/ready計240秒/drain計600秒/CPU検査1200秒/追加60秒が揃うときだけ先へ進む。今回の前提ではInput復元・環境構築・環境検査を合わせて752秒以内に終えないと新疎通へ進まない。時間不足なら3hや試合/更新数を短縮せず原票保存して止める。

起動時preflightはlive予算/refreshを再取得し、ビルド時の予算と違えば新しい保存版の割当前に再生成を要求する。回収終端でもNotebook外の起動・終了を含む実GPU消費をquotaから再計算し、累計8h・予約0を満たさない場合は合格票を出さない。出力1GiB・故障reserve64MiB・ローカル回収空き12GiBを維持する。旧A/B計画で起きたJSONバイト差と浮動小数時計の誤判定を避け、同梱storage policyのbytesとclock演算のULPだけを検査する。

30秒GET/SSEと300秒無応答検出をwatch.pyへ接続した。API runningだけではタイマーを戻さず、旧版の原票/POST lockを保持してCodexが同条件で再アップロードする。監視スクリプト単体はPOSTしない。旧実行の残余GPU予算が未確定な場合は本学習を二重起動せず、自動監視と全回収を続けてterminal後に残予算で再確認する。これは既定8hを緩めないための条件で、手動停止の再指示待ちを再導入するものではない。Macでは監視中にcaffeinateを併用し、終端でSSE/無応答検出器/スリープ防止を終了する。

## 検査範囲と次の工程

Python3.10構文、実4セルの外部境界をstubにした連続実行、合成main台帳を使った独立監査、時間/保存期限/最低更新/replay/CPU load受領票/同GPU/候補改変/欠損/prune/無応答・終端監視などを回帰検査した。件数と結果の正本は[verification.json](verification.json)。合成checkpoint bytesは一度もモデルとしてロードしていない。

既存291のbatchでは勾配cos0.9331で、勾配競合を減らせるという説明は裏付けられていない。今回の本学習はα1→0の単独比較として準備し、αや採否を変更しない。固定runの候補差と、別training RNG/逆順再学習での手法再現性を区別する。CPU計時ゲート・24疎通・1770性能カード・最終ZIP/投稿は別工程のまま、合格/実行済みにしない。

次は本学習の起動・連続監視・全回収を実施する工程。起動前にlive確認→再build/軽量検査→コミット→preflight→executionコミットを行う。今回Kaggle上に新保存版は作成していない。

[Notebook](../../kaggle_nb/notebooks/reward_r1_main.ipynb) / [live確認](live_readiness.json) / [実行手順](README.md) / [元の公平条件](../2026-10-19_reward-r1/design_review.md)。
