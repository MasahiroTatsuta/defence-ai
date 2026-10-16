# 固定相手adapter初回失敗の回収

2026-10-17。defence-ai260 v1/kernel139048325はセル実行前にpapermillが停止した。
生成Notebookのmetadata.kernelspecが空だったため、`No kernel name found in notebook and no override provided.` が発生した。生成器の実装不備。

元API原本・inventoryを含む5ファイル/214,935 bytesを全サイズ/SHA照合。
最新GETの保存4セル・版1・CPU/Private/offline/image/Input226 v1＋新版Dataset v1・エラーログ・出力一覧0件が一致。
試合開始0/検証0/4、性能0。青側Notebookは解除・起動していない。
監視24515/caffeinate24516は00:26 JST頃に停止。旧失敗原本とPOST lockを保持する。

再開では別のretry1実装・Notebook・新slugへカーネル指定を追加し、同じ4カード/seed/重み/限界で未開始分を実行する。
カーネル指定の欠損を検査に加え、旧保存版の上書きやPOST再送は行わない。

[独立照合](failure_verification.json) / [照合コード](verify_failed.py)。
