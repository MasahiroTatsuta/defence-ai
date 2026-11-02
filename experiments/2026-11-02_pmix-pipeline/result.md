# Pmix Notebook・回収監視・原票監査の接続作業（未完成）

変更前の研究成果をコミット4f909856に保存。今回のKaggle/API/投稿・GPU・対戦は0、既存3件のAPIキャッシュ変更は保持した。

Pmix候補の提出Policyアダプタに、実際の固定package全SHA照合が通った後のmodel.pth SHAをepisode証拠へ記録する変更を追加。旧候補と原本は変更せず、candidate_manifest.jsonに全SHAを保存した。共有Source形式で旧Source manifest/承認票を除いたpreview ZIPと4セルNotebookを生成。最新版はpreview_v4.ipynbとsource_reference_v4.json。先頭セルと候補run_native.pyは常に起動を拒否する。2セル目はSource ZIPの全memberを照合してから一時領域へ展開するコードだが、GPU実行・API監視・回収をつなぐ第3・第4セルは明示的な未実装停止であり、実行用Notebookではない。旧版previewとZIPも保持。

archive_audit.pyの旧案はSource参照票を誤った平坦な構造で参照していたため、実際のshared-source-input-v1のreference.archiveとmanifestに修正。加えてOutput一覧と保存ファイルの一致、全inventory SHA、保存4セル、version・環境・Input・Source参照を検査する。過去のKaggle 476の実原票360ファイルを、当時の事前固定execution/spec/Source referenceと照合し合格。不正Source SHAは拒否した。これは旧試行の形式回帰であり新Pmixの実測ではない。

episode_audit.pyは回収された16件について実episode、教師票・公式得点probe再計算、seed、相手種別とPolicy SHA、4自機/非学習者replay、moments block SHA、両群初期物理とGPU UUIDを照合する候補。audit_pipeline.pyがSource bundleの全SHA、保存archiveとepisodeの順に接続する。API起源や署名・公開Source版の独立検証、実原票を生成するNotebook/runnerとの配線、固定batch報告・他のnative制約はまだ未接続で、いずれも本学習解放票を発行しない。旧O1_raw原票は群・経路違いで拒否した。実Pmix原票は存在せず、この監査を実データで通したとは扱わない。

monitor_logic.pyは300秒の実進捗タイマー、終了後全回収優先、予約/実行枠不足時停止、旧原本/POST lock確保後の同条件再POST要求の判断関数。running/ポーリング成功で進捗時計を戻さない。合成状態で境界299/300秒と各停止・回収を確認した。実API/SSE/response_watch.py/POST/旧版並行全回収への接続は未実装であり、監視や再POSTを実際に開始していない。

verify.pyでPython3.10構文、Source bundle全SHA、4セル、起動拒否、監視判断、旧476の360原票と不正SHA拒否に合格。ローカルTorch/numpy/Ray/ASRC起動0。実Pmix Source公開、Kaggle実行、保存版API照合は未実施。

現ディレクトリ約22.4MiBを32MiBで保守予約。前回条件付き16GiB予算16,617,553,534 bytesへ加算し、16,651,107,966 bytes/16GiB、余白528,761,218 bytes。既存研究10GiBの保守予約は9,909,440,051 bytes。GPU案は旧消費込み72,220.573秒/21hのまま、21h/16GiB案は未承認で実quotaも未照会。

残作業：正規Notebook第3/4セル・Source Input版・B26配置・通常教師の実runner・GPU予約/新承認と監視/300秒同条件POST・全API回収・旧版の終端監視、各結果からの本監査への実データ配線、固定batch/公式制約/独立release gate。このためユーザー依頼の接続全体は未完成で起動不可。追加実装と検査が必要。
