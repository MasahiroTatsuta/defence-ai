# Claude Code 向け入口

共通作業指示と最新の現在地を読み、会話履歴に依存せず再開してください。

@AGENTS.md
@docs/RULES.md
@docs/HANDOFF.md

別エージェント/別マシンへの移行手順は [docs/AGENT_TRANSFER.md](docs/AGENT_TRANSFER.md)。
最初に `python3 tools/handoff_status.py --verify-local` を実行すると、学習・対戦・POSTなしで主要状態を確認できます。
詳細な過去記録は必要箇所を参照し、毎回すべてを読み込み直さないでください。
共通ルールの更新先は `AGENTS.md` / `docs/RULES.md` とし、このファイルに複製しないこと。
