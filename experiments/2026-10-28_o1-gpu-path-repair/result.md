# GPU予約台帳・環境検査パスの修正と回帰（2026-10-28）

**修正とローカル回帰47件を完了。実GPUは未確認、STOPを維持。**
新しいKaggle照会/POST/対戦/学習は0。R0/教師値/採否/seed/重み/各3hは変更していない。

## GPU予約

kaggle_nb/gpu_reservation.pyにstdlibの予約集計を追加し、O1のprepareとpushへ接続した。

- 一覧のenableGpu=false/version0やAPI予約0では解放しない。
  execution/request/POST lockから準備中・受付不明・実行中を拾い、GPUの最大leaseを保持する。
- 終端だけでは解放しない。全回収inventory/保存版metadata・statusと、独立監査票・quota精算SHAが一致した版だけ精算する。
- 同じowner/slug/保存版の参照aliasは1件、別の保存版は別件。資源条件や精算状態が矛盾すれば拒否する。
- 過去の確定使用量と現在のAPI申告の大きい方を使用。API値が小さくなっても791.355秒を帳消しにしない。
  quota更新は自動リセットせず、明示的な引継ぎがない限り拒否する。
- API予約の帰属内訳がない場合、ローカル予約との重複を推測で控除せず追加計上する。
  過大計上で起動を断る可能性はあるが、過小見積りで8hを超えるPOSTを許さない。
- prepare/pushを同じファイルロックで直列化。POST直前にも最新quota/実行枠/台帳を再検査する。
  POST後の二重呼出しはrequest原本を上書きする前に拒否する。
- POST前の準備票だけは、排他下でexecution/requestのSHA付き取消票を残して解除できる。
  受付不明/POST lockがある版はローカル取消できず、取消票のある版へのpushも拒否する。
- 未確定の外部active版はpull metadataで確認し、版/ハードウェアが未確定なら拒否する。

実事故の原票（一覧GPU=false、version0、予約0）を使う回帰で、
旧キューGPU3600＋新疎通3600＋将来本学習25200＝32400秒を拒否することを確認した。
過去4版の精算後データからは消費791.355秒を継承する。
古いquota票を使う机上では疎通lease上限2808秒、本学習25200秒と合わせ28799.355秒。
このdry-runは現在のlive quota確認・起動許可・完走保証ではない。

## 環境検査

入力RUNTIME・出力OUT・配布DIST・Source receiptを明示するCLIに分離した。

- RUNTIMEのbinding.json/distribution.jsonを、検証済みSource receiptのbytes/SHAと照合して読む。
- OUTは別ディレクトリとし、環境検査報告だけを書く。manifest本体をOUTへ複製しない。
- 初期重みを検証済みRUNTIME内に限定し、元の315tensor/有限値・指定版/CUDA backward検査は維持。
- 実際の生成Notebook SECONDセルをローカルのstdlibスタブで実行し、RUNTIME/OUT/DIST/receiptの4引数が渡ることを確認。
- 旧helperが空OUT/distribution.jsonを探して失敗する状況をスタブで再現し、新helperで通ることを確認。
  実torch/ASRC/Rayをローカルでimport・起動した検査ではない。

修正版Input候補は100 member、旧99 memberのうち98件を全bytes維持。
変更はhelpers/environment_check.py、追加はhelpers/environment_manifests.pyのみ。
Source/Smoke/Mainの4セルpreview計12セルを構文確認し、旧配布物・失敗4版全46原票のSHA不変を再確認した。
元train/ReplayBuffer/Generator/Agent/モデル/4完走32更新/3秒7.5GiBは変更していない。

## 回帰と残作業

予約28件、環境パス10件、launcher連携9件＝47件合格。
環境検査のTorch/wheel/CUDAはスタブ。実GPUの互換性・固定batch・疎通合格へ昇格しない。

旧Source Inputと旧checks.jsonは上書きせず、新環境検査を含まない旧票をlauncherが拒否する。
新Inputの公開・新しいprepare/チェック票・live枠/容量/全工程予約確認と、
O1の実sampled batch自体の旧control loss/gradient/Adam一致・padding検査の整備が残る。
今回STOP解除、実GPU実行、提出ZIP更新は行っていない。

[検査票](verification.json) / [Input候補](preview.json) / [過去票による予約試算](historical_ledger_dry_run.json)

## 監視時のeffortについて

ユーザーからhigh運用時にDNSエラーが起こりやすいという観察と、夜間一気実行はmediumがよいかという質問を受けた。
提案は、設計/難しい不具合修正をhigh、事前検証した夜間の実行・必要時の修正をmedium、
単純な状態確認だけならlowとする。DNSとhighの因果は未確認で、設定は変更していない。
監視ループはモデルへ反復入力せず低負荷スクリプトで実施し、完了/新エラー/要対応変化だけ通知する。
DNSについては発生先（Codex側かKaggle接続側か）・時刻・例外を分けて調べる必要がある。

OpenAI公式はeffortを速度/トークン/品質の調整として説明しており、mediumはバランス重視、highは難しい推論/修正向けとしている。
DNSエラーを減らす保証はこの資料からは確認できない。
https://developers.openai.com/api/docs/guides/reasoning
