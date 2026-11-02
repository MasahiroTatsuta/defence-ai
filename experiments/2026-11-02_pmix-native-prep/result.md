# Pmix専用native・監査・予算の作業状況（未完成）

変更前の候補Sourceと研究記録をコミット4cab385eに保存し、既存APIキャッシュ変更は保持。実Kaggle・GPU・公開・対戦は行っていない。

## 専用起動の候補

旧475の4完走/32更新を保持しつつ、Ctrain4、Pmix4に加えてPmix経路検証専用4+4の独立実行を提案する。後半は実際のmatch index 4..7を使用しH4/C0/B26×赤青を網羅。追加8戦も学習器を使うため実32更新×2が生じるが、候補の本学習や性能標本へ加算しない。新seed 27810004..011を、監査スクリプトとSHA付きファイル一覧で照合し既知重複0/読取エラー0。未知C++ RNGは未保証。

route_offset.pyで後半indexをPmix/smoke/4試合に限定し、不正offsetを拒否。candidateは前回の候補Sourceの別コピーで、4件×2のroute config、offset接続、旧起動拒否を保持。candidate_v1_before_independent_routeは途中設計の保管で、実行結果ではない。candidate_manifest.jsonは改変後の全SHA。arm_plan.pyは4群のseed/教師/実行数の静的カードを検査し、native_runner.pyは専用4群の処理案を持つがCLIで必ず起動拒否。API Input、実配置、予約、監視を満たす正規起動器にはまだ接続していない。出力を正規のraw receiptへ変換する部品、Source依存性・教師/固定batch両群の実Kaggle検証は未了。Source既存の古いmanifest/承認票は新Sourceの証拠ではない。

## 回収と監査の候補

archive_audit.pyはローカルに既に保存されたAPI inventoryの全ファイル、SHA、保存4セル、version、GPU/private/image/Input/terminal statusおよびsource receiptを検査する。API自体からの取得器ではない。route_receipt_audit.pyは別途原票が存在する前提で16件のindex/seed/通常教師・両群初期物理・固定相手・replayを検査する。両者は不完全な設計部品で、どちらも本学習の解放票を発行しない。source receipt自体の真偽、実処理からその原票を生成する配線、GPU UUID・保存版コードからの再計算、同期physical RNG、全API回収と独立署名を結合する処理は未実装。旧O1_raw用の解放票は転用しない。

人工データでarchiveの改変、16ケース重複、offset不正、空/non-native原票を拒否。標準Python構文と4群カードを検証。実native証明ではない。ローカルTorch/numpy/Ray/ASRC起動0。

## 条件付き予算再計算

[budget.json](budget.json)：旧消費39,120.573秒を継承、前案69,820.573秒に独立経路8試合の追加予約2,400秒を加え **72,220.573秒**。前案20h（72,000秒）では不足するため、新候補は**21h（75,600秒）**、余白3,379.427秒。2,400秒は予測予約であり実Kaggle測定値ではなく、nativeの期限・試合時間・GPU quotaで再確認する。完全本学習retryは含まない。

旧原本/前回候補保存に加え、本候補と旧revisionの16MiB、追加経路出力・失敗枠256MiBを全予約して **16,617,553,534 bytes / 16GiB**、余白562,315,650 bytes。前回16GiB案には今回のSource準備8MiBも加算済み。CPU実行829件/全工程168h案は変更しないが、GPU上の追加8件を性能件数へ混ぜない。実行前に保存先2コピー・新Source/input展開・再試行を含む実測で再試算する。

未完成項目：専用Notebook公開版構成・相手Input展開・正規実行ゲート、監視/300秒再POST、全API自動回収、上記独立監査への実原票配線、同GPU UUID/教師/固定batch/初期RNGの事実照合、GPU quotaと配布/Input現在版、追加予算のnative実測。21h/16GiBは未承認。旧条件・失敗原本・採否条件を変更せず、起動不可のまま。既存ユーザー変更は保持。
