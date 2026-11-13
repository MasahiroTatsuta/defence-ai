# Claude Codeの開始文

同じMacの `/Users/masahiro/dev/defence-ai` をそのまま開く。Git cloneだけでは重み・配布・全回収原票が揃わない。別マシンへの移動方法は[AGENT_TRANSFER.md](AGENT_TRANSFER.md)にある。会話の転載や認証値の貼り付けは不要。

以下を最初の指示として使う。

```text
このリポジトリの作業を引き継いでください。
作業場所は /Users/masahiro/dev/defence-ai です。

AGENTS.md、docs/HANDOFF.md、docs/RULES.md、docs/decision_log.mdの最新記録、
docs/AGENT_TRANSFER.md、experiments/2026-11-13_g1-deadline-performance/design.mdを読み、
python3 tools/handoff_status.py --verify-local と、後半設計の admission.py で現在地と残時計を確認してください。
実行前には kaggle_nb/notebooks/notebook_cells.md も読んでください。

次は探索160戦用Notebook・統計・全回収controller・最小監視の凍結接続です。
条件と予算が成立すれば、先頭8戦の全回収・独立検査後に残19jobをCPU最大3並列で進め、
全回収・独立監査・同一R0の最終出力とレビューZIPまで継続してください。
新しいモデルやsubagentの並列呼出しはせず、正常待機は低負荷scriptだけにしてください。

元期限は2026-11-14 11:57:41 JST、17h票の準備開始の最終時刻は11月13日18:57:41 JSTです。
期限を取り直さず、準備の実開始・完了票と未消費工程からPOST前の残予算を再計算してください。
この票で間に合わない場合は、新規起動せず、理由と同一R0の成果物を残してください。

Source655のAgent bytes・315テンソル・閾値・160カード・85seed予約・元採否式を変えないでください。
既存CPU/Source retryは各1回消費済み、追加retry0。エラー時の原票とPOST lockを保持してください。
G1の独立追試360戦・実ZIP7・採用は未解放です。探索が有望でもR0を維持してください。
競技投稿やチェック操作は行わないでください。

既存の未追跡原票とtracked cache変更5件を消さず、完了済みcontrollerを再起動しないでください。
Kaggleの新規POST前はfresh Input/live枠/残時間/保持を確認し、旧494/495のCPU2枠を予約してください。
```

## 引き継ぎ時点の確認

- 2026-11-13 17:36 JSTに読取り検査合格。17h票はこの時点で期限内、未起動。開始可能性は再開時に再計算する。
- [G1 native/資源](../experiments/2026-11-13_g1-native-resource/result.md)は主32戦error0、796原票全回収・独立検査済み。663〜666のfailedは保持済みの履歴で、現在の未解決実行ではない。
- [後半票](../experiments/2026-11-13_g1-deadline-performance/full_pipeline_budget.json)は探索160＋回収/監査/R0出力17h。設計8MiBだけ発効し現在16,479,458,033bytes、後半448MiBは未発効提案。設計[成果物](../experiments/2026-11-13_g1-deadline-performance/DELIVERY.md)と実行完了を混同しない。
- 新GPU/学習/競技投稿0。新G1監視は起動していない。旧494/495の別script監視のみ継続している。
- 同じMacなら既存の認証経路を使う。`.env`やトークンを会話・Git・引き継ぎZIPへ含めない。

この文書は後半の新しい実行解放票ではない。具体的な凍結実装、seed閉鎖、fresh Input/実枠確認と残予算の検査を省略しない。
