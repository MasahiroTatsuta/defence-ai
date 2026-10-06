# EP1：護衛との距離による標的順位の実験実行

変更前は `a0edec6`。規則・6確認点・段階条件は [前回の固定仕様](../2026-10-06_escort-target-ranking/validation_plan.json) と [selection_probe.py](selection_probe.py) に従う。通常Aが対照。元標的が全ゲート成立のときだけ、同じゲート成立候補（元標的も含む）を味方護衛への3D距離、raw RNorm、観測indexで選ぶ。敵役割・全機の真値位置を選択に使わず、実残弾・NN観測・hidden・射撃履歴は自然な値を維持する。

元30 helper、Agent、固定L50、ZIP、旧imageと環境指定を維持し、追加7 helperで接続する。`TF1` / `target_fallback` は元検査器の「targetのみ変更」という保存形式の互換ラベルであり、EP1の判断はEP1規則へ置換済み。追加TF1/TF2/TF2F射撃を有効化しない。実験の識別は `ep1_manifest.json` のmodeと固定execution/campaignで行う。

全推論の実引数前後、入力、hidden前後、logitsを型・shape・全bytes付きで保存。初回ロード前と実forward前のRNG SHAを区別し、追加forwardやwarm-upを行わない。共通側録は全variant同一。全側録を一致assert前に保存し、maskの禁止スロットの正規-inf以外を拒否する。NN側録は逐次保存・非圧縮512MiB上限、元4ストリームの128MiB上限は変更しない。側録計算・保存を含むPolicy実時間＋deploy adapterを3秒未満で検査、RSS7.5GiB/4vCPU/外側1800秒/Notebook6時間を維持する。

読取り8戦→動作8戦→新規20 seedの160戦、計176戦を26 Notebookへ固定。各診断段階は最初1対だけ開始、原票回収・独立検査の合格後に残りを最大2系統で実行。各対は同じNotebook/CPU。defence-ai124..149は予定slugで、開始直前に所有一覧で不存在・Input版・旧imageを確認してPOST一度。未知応答後の再送、CPUを選ぶ再試行、許容誤差追加は行わない。異常なら新規開始停止、別系統の実行中成果物は回収する。

読取りは保存通常Aとの全物理/行動/観測/RNG/結果一致、新しい対の全NN bytes一致が必須。動作・本比較は初変更前の全一致と候補自身の判断/ゲート/targetのみの指令を検査し、候補介入後の未来を保存Aと同じとは仮定しない。主指標はH4の20 seed赤青平均の対応差/SE、正の2SE・SE>0・エラー0・負の2SE悪化フラグなしでも独立追試候補のみ。自動採用しない。

軽量検査は次のコマンド。MacでASRC/Ray/torch/pickleを起動しない。

```bash
.venv/bin/python experiments/2026-10-06_ep1-execution/verify.py
```

実行版の保存後、認可済みcampaignの最初1対と段階監視を開始する。

```bash
.venv/bin/python experiments/2026-10-06_ep1-execution/start_watcher.py --launch
.venv/bin/python experiments/2026-10-06_ep1-execution/controller.py --status
```

監視はMacの電源・通信・蓋を開けた状態が必要。通常idle sleepはcontroller生存中だけcaffeinateで抑制する。手動Save/POSTの追加は不要。[実装・軽量検査](result.md) と [開始記録](launch_result.md) を参照。
