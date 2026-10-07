# EP2の実験接続と段階CPU検証

2026-10-07。変更前はf3e1255へ保存済み。534ce7bで事前固定したEP2規則を同一SHAで実験専用runtimeへ接続した。元NN標的が全発射ゲートを満たす場合だけ、自軍護衛との観測相対位置・速度の内積が厳密に負の候補を、現在の3D距離/raw RNorm/indexで順位付けする。接近候補0・護衛死亡なら元の射撃を保つ。元標的のゲート失敗やtarget0も無変更。

既存の冷起動validatorの選択呼出しだけをASTで差し替え、全NN観測/実引数/hidden/logits/masks/RNG/行動のbytes側録を保存する。元30 helperと共通NN4 helperは不変。TF1という内部variantはtarget-onlyの計測形式を使うための値で、TF1/TF2/TF2F/EP1の規則を追加実行するものではない。通常A/L50が対照。現行Agent・重み・ZIP・依存関係を更新しない。

[campaign.json](campaign.json) が32 Notebook・184戦の固定計画、[execution.json](execution.json) が元原票/コード/入力/重み/imageのSHA。新規slugは193〜224、全v1。旧124/129/151のerror・原本・POST lockは別フォルダへ保存されたまま。

| 段階 | Notebook | 試合 | 開始条件 |
|---|---|---:|---|
| 読取り診断 | 193〜198 | 12 | 最初1対だけ開始、回収後の全原票合格で残り5対 |
| 実動作診断 | 199〜204 | 12 | 読取り12戦合格後に最初1対、合格後だけ残り5対 |
| 新規性能比較 | 205〜224 | 160 | 診断24戦・観測8分類の原票合格後だけ開始 |

診断は既存通常Aから固定した6条件/8確認点、各対を同Notebook/CPUでA_reference→EP2_readonlyまたはA→EP2とする。Inputはdefence-ai4 v2・11 v1に加え、条件ごとの173/174/175/176 v1。旧102をInputに指定しない。元Aとの全物理/観測/行動/RNG/結果/参照共有関係一致を必須とし、同CPU対の全NNをbyte-exactに照合。実動作は初変更まで完全一致、無変更なら最後まで一致。CPUの引き直し・不一致の近似通過をしない。

護衛死亡時に元NN射撃が可能な例は全80通常Aに存在しなかった。死亡分類を実測へ偽造せず、保存変更例の派生fixtureとruntime/原票検査器の無変更assertで検査する。他の未観測分類は開始を拒否する。

性能は未使用20 seed26100710〜29×赤青×H4/BenchMark×A/EP2。順序は前回固定どおり、成績で打ち切りやseed変更をしない。主H4のseed赤青平均対応差とSEで、正の2 SE・SE>0・エラー0・相手/陣営の負2 SE悪化フラグなしでも独立追試候補まで。確認seed26100730〜49は予約のみ、自動開始/採用をしない。正式no_candidate_selectedを維持する。

Kaggle CPU4・Private・offline・固定image、1試合1,800秒/Notebook21,600秒、行動3秒/メモリ7.5GiB。各段階の最初1対以降は最大2系統。次の開始前に前提原票を再検査し、異常・欠損・NaN・制限超過では新規開始を止め、他系統を回収する。開始ゲート失敗でも実行中の別系統を監視し続ける。通信中断はGETで同じ保存版の取得を再開し、POSTを再送しない。空出力error/completeもAPI6原本を保存し、成功へ加算しない。

ローカルはstdlibと小さいインターフェーススタブのみ。32 Notebookの全4セル/埋込みSHA、101保存変更入力の独立接近順位・匿名ID/入力不変、8診断点×4modeの32実adapter fixture、境界10/異常9/元6ゲート失敗、追加24 adapter guardを検査。保存通常A6件の全4ストリーム/4,789 NN推論/8固定点を独立再検査した。元修正済みNN検査関数のASTは不変、実captureのスタブ6forwardで追加推論0・6破損拒否、空出力/転送再開/改ざん/5失敗系統/開始ゲート、184カードの段階制御と20seed SE/ゼロSE/悪化フラグも検査する。[verification.json](verification.json) が合格記録。実ASRC/Ray/torch/pickleをMacで実行していない。

実Kaggleの開始・最新状態は [launch_result.md](launch_result.md) を参照。軽量検査を実対戦/NN互換性や性能改善の証明とは扱わない。診断・性能・独立追試・最終提出の残検査は別々に記録する。
