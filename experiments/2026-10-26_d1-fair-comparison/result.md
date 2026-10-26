# D1両陣営・複数相手の資源確認と公平比較（実行中）

D1の初回4戦/0許容中立性を継承し、同一ZIP/重み/射程/観測/報酬のまま固定比較へ接続した。
[計画](PLAN.md) / [変更前保存条件](plan_before_implementation.json) / [軽量14検査](verification.json)。

先行H4赤26600100のF/D1（探索guard固定2カード）＋B26青26600000のD1/F（追加診断2カード）を434v1へPOST。
保存OUT2026-10-26T11:19:44.799517UTCで実開始を確認。
先行4全原票・独立検査後だけ残保護7条件14戦を解放。部分guardのスコアを採否へ使わない。
全10相手/陣営の資源ゲート後、B26主20seed赤青80戦→通過時のみguard残64→全保護80判定。
両探索ゲート通過時だけ別50seedの360追試へ進む。未開始段階を自動で成功へ加算しない。

1 Notebook最大14戦へまとめ、カード/seed/pair内順序を維持して探索14本＋追試29本へ削減。
旧条件最大×1.5と付帯原票固定費7,419,643bytesは下げず、全保持/全将来/追加2診断/再試行/最終ZIPを
5,315,497,449bytes（4.95044GiB）/5GiBへ予約。
後続の資源実測が上振れすれば、固定境界を緩めず未開始段階を止める。
新探索24h期限は2026-10-27T11:14:13.760943+00:00。旧初回4h時計は変更していない。
CPU4/private/InternetOff/固定image/Input/実4セルは保存版で照合。3秒/7.5GiB/warmupなしを維持。

起動前HEAD整合性でcontrollerが一度停止。a01はPOST前で、原本/失敗状態をcontroller_failures/001へ保存。
ソースのコミット確定後、同条件・同時計のa02で再開した。対戦失敗/再POST/成功試合へ加算0。
現在controller session93950、低負荷attention62063。正本はstate/runs/watch_state/live/response_watch。
30/60秒・状態変化だけ読む。新保存応答300秒なし同条件再POST、旧版も全終端・全回収・検査まで継続。
現時点は資源試験実行中で、性能優位/採用/最終ZIP準備完了は未認定。新GPU/学習/SIGNATE投稿0、旧ready不変。

## 先行4戦の回収（11:52 UTC）

434v1のH4赤/B26青4戦を全回収・独立検査、error0。全222原本/4,721,646bytesを照合。
両pairの初期物理/公開RNG一致、manager/factory設定差分0、実PolicyのF=false/D1=trueを確認。
最大factory＋初回1.101847秒。うちH4赤2は元guard先頭、B26青2は追加診断で性能へ加算しない。
残H4青/C0赤青/A25赤青/BM赤青14戦を435v1へPOST。全18と資源ゲートの完了待ち。

## 18資源戦・主先行2戦の受理と監視再開（14:51 UTC）

435v1の残14戦を全回収・独立検査し、資源18戦/全10相手陣営条件のゲートに合格。
全将来・再試行込み予約5,263,693,336bytes/5GiB、探索残予測11.69h・追試26.17h。
固定B26主80の先行2戦436v1も完走し、全回収・独立検査に合格した。受理累計20戦、
性能標本は主2/80＋部分guard16/80、追加資源診断2戦は性能へ加算しない。採否は未判定。

再開時に旧ローカル監視PIDは不在で、436の保存状態はcompleteの回収中/DNSエラーだった。
DNS復旧後の同保存版再回収ではAPI metadataのlastRunTimeだけが変わり、原本上書き防止で停止。
中断時の全50ファイル・失敗watch状態・SHA台帳をrecovery_historyへ保存してから取り直した。
50ファイルの元bytes/SHA保持と再取得分の一致を検査し、metadataはlastRunTime以外の全項目一致、
それ以外の49ファイルは全bytes/SHA一致。全出力独立監査も通過し、対戦再POST/再実行は0。
正本はruns/003_D1_exploration_main_001_a01/recovery_history/*/resume_verification.json。

再起動時にDesktopの候補ZIPが不在だったため、submissionsの固定SHA一致ZIPを同じ場所へ復元。
候補bytes/重み/seed/採否/期限は変更していない。controller session5803/PID2086で残78戦へ進む。
低負荷attentionはsession37622、全起動版の監視・全回収・独立検査まで継続する。
DownloadsのR0原票2件も前回SHAと一致し、10/24提出の新しいサーバー結果は今回も未取得。
