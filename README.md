# 第5回 空戦AIチャレンジ — オープン部門

ASRCAISim1を使う空戦AIの開発・学習・評価記録です。**2026-11-10現在はR0を維持**しています。

別のエージェントで再開する場合も、まず以下を読んでください。

1. [共通作業指示](AGENTS.md)・[必須ルール](docs/RULES.md)
2. [現在地と次の作業](docs/HANDOFF.md)
3. [Claude Code / 別環境への引き継ぎ](docs/AGENT_TRANSFER.md)
4. [判断の履歴](docs/decision_log.md)

Claude Code向け入口は[CLAUDE.md](CLAUDE.md)です。会話履歴がなくても上記から再開できます。

最新の確定結果は[配布v1.2.0での資源30＋探索240戦](experiments/2026-11-06_v120-resource-performance/result.md)です。
Ctrain/Pmixは改善ゲートに不合格で、追試540戦を開始せずR0を維持しました。新版の実ZIP7戦は未実行です。

現在地を確認するだけなら、次のコマンドを使えます。対戦・学習・POSTは行いません。

```bash
python3 tools/handoff_status.py
python3 tools/handoff_status.py --verify-local
```

ローカルはIntel Mac・8GB・GPUなし。ローカルでRayやASRCAISim1を起動しません。
実対戦はKaggle CPU、学習はKaggle GPUで行います。

重み・提出ZIP・配布wheel・回収原票にはローカル/専用Kaggle Inputに保持するものがあります。
GitHubだけで実行に必要な全成果物が揃うとは限りません。取得元とSHAは引き継ぎ資料を参照してください。
