# TF2射撃入力の診断を開始（2026-10-04）

実装・軽量9群を`8e07aa5`へ保存後、23:14:16 JSTに監視器を起動。23:14:22 JSTに最初の2試合をPOST一度で開始した。

- 実行先：[defence-ai64 保存版1](https://www.kaggle.com/code/masahirotatsuta/defence-ai64)、kernel ID `137046417`。
- 23:16:11 JSTのGETで`running`。保存4セルSHA/実旧image/CPU/Private/Internet Off/TPU Off/Input defence-ai4版2＋defence-ai11版1を照合済み。
- 診断は26100410/Blue/BenchMarkの元TF2と同じ行動＋推論前側録の2試合。174秒のBlueF3の全観測/hidden/RNGを後者だけ側録する。
- 回収検証0/12、再推論0/9、性能標本追加0。Kaggle実環境の復元・NN・対戦完走はまだ未回収。開始中の保存版Outputは0で、空ログを成功へ変換しない。
- 監視PID `44485`、idle sleep抑制PID `44486`、両稼働確認。campaign ID `6f14d7eb3c3b994562e1de18f777265f25203fa5b5b81045a6d08585d1fbe653`。

最初の原票/保存TF2再現が成功した場合だけ、defence-ai65版1の4試合とdefence-ai66版1の6試合を2系統で開始・回収する。全12件の独立回収検査が成功した場合だけ、defence-ai67版1へ9スナップショットの再推論を開始する。
異常で新規開始を止め、別系統の実行は取り消さず回収する。追加の手動Save/POST/実行操作は不要。

最初の事前GETはシステムPythonのCA不足で停止したが、POST前だった。既存venvのcertifi CAを指定してTLS証明書検証を維持し、認証済み所有一覧で64不存在とInput版を確認した。監視にも同じCAを使用する。
Mac電源/通信・蓋を開けた状態が必要。開始済みKaggleは独立して動くが、次の自動開始と回収はこのMacの監視器が行う。通常idle sleep抑制は監視の終了まで。

[実装と段階ゲート](README.md)、[固定された開始確認](launch_observation.json)、[軽量検証](verification.json)。最新状態は`controller_state.json`、原票検証結果は各jobの`recovery_report.json`を参照する。
元Agent/L50/ZIP/正式no_candidate_selected・TF2不採用を維持する。1判断の入力差から長期性能を判定せず、提出前残検査・GPU NaNの課題も従来どおり残る。
