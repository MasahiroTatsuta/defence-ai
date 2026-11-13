# D0成果物の読み方

`result.md`が結論。`mission_viewer.html`は全160戦・両側320視点のオフライン閲覧用。
Chrome/Edge/Safari等のDecompressionStream対応ブラウザで開く。

- `all_agent_calls.csv.xz`：全274,202行の指令・観測派生表。時刻は3秒間隔で独立照合。
- `all_team_frames.jsonl.xz`：83,332フレーム。位置・合法観測の敵航跡・護衛距離。
- `case_team_summary.csv` / `mission_cases.csv`：320視点の集計。相手側と自軍を混ぜない。
- `command_delay_intervals.json`：通過指令3,239件の遅延/弾数対応。native Shotの原票ではない。
- `source_pins.json` / `case_sources.json`：既存の回収原票へのSHA付き参照。
- `independent_check.json` / `supplemental_independent_check.json` / `viewer_browser_check.json`：検査証拠。
- `next_probe_spec.md`：残る欠測を測る次工程。起動許可/固定Source/seed予約の代わりではない。

レビューZIPは競技へ直接投稿する形式ではない。内側の`selected_R0/learnerr0_v120_20261112_ready.zip`が既存の提出用R0で、今回の診断で性能を変更していない。R0本体はSHA62b9283d…77ee13、4,538,975bytes。
大きな元rawは従来の回収先を保持しており、このZIPへ再複製していない。完全な原票再監査には同じリポジトリのローカル原本または対応保存版からの再回収が必要。

同じMacでは`python3 tools/handoff_status.py --verify-local`で現在地を読取り確認する。完了済みの解析/生成器を状況確認用に再起動しない。
再現を行う場合は独立した出力先にコードを複製し、元原票・受付票・SHAを保持する。ASRC/Ray/torchをローカルで起動しない。
