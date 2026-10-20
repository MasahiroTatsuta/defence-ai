# CPU公平比較の準備（2026-10-20）

確定重みR0=epoch30/13855保存更新、R1=epoch22/13936保存更新を、294の完了票/全1526原本/候補証明書と結び付けた。C0は元提出ZIP、保留A25/B26は元実験ZIPとGPU270証明書を固定した。C0の13ファイルからの差はmodel.pth/checkpoint.jsonだけ。作業用重み2本をcheckpointsへSHA照合コピーし、[台帳](weights_manifest.json)へ記録した。

| 準備物 | 状態 |
|---|---|
| 新24疎通のカード・順序・seed26110101 | 固定済み |
| 元1770性能カード・20/50 seed・採否 | 変更なし、計画のみ |
| 初回C0→R0→R1/H4赤3戦Notebook | 生成・構文/軽量検査済み |
| 同CPU/fresh process/物理・RNG/重み投影の検査 | 既存の実測済みCPU経路を接続、今回native未実行 |
| 新cold計時ゲート | factory＋初回公式応答/全公式応答3秒未満、RSS7.5GiB未満・CPU4・warmupなし |
| 全原票/API metadata/保存コードの独立監査 | 初回3戦用を実装、今回の実原票は未生成 |
| Kaggle live確認/実行版割当/POST/native | 未実施 |
| 残21疎通と1770性能戦の実行接続 | 初回回収・24疎通・予算確認を条件に次工程へ残す |

Python3.10 AST・隔離PythonでのMLなしimport・元1770カード完全一致・段階ガード・重み以外の投影不変・固定保留相手の重み選択・factoryを1回だけ呼ぶ検査・3秒境界/NaN/RSS/CPU数/warmup拒否・回収inventory破損拒否を軽量検査した。件数と結果の正本は[verification.json](verification.json)。ローカルtensor/pickle/torch/Ray/nativeの読込み0であり、CPUの制限内完走や性能改善を保証しない。

出力は全体5GiB（疎通256MiBを先に予約）、空き10GiB、各試合1800秒の上限を維持。初回Notebookは最大8hの枠を持つが、対戦は3試合だけ。後続の原票回収とseed単位集計器をつなぐまでは性能への解放を拒否する。旧T1/274の不通過・提出物・今回のGPU原本を保持した。

ユーザー指定の「監視段階に入ったらDownloadsの最新パッチ結果も確認」を[手順](README.md)と[pending確認票](pending_download_check.json)へ保存した。今回Downloadsの確認はまだ行っていない。
