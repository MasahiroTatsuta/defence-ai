# adapterのNotebook指定修正と同条件再実行

## 2026-10-17 08:16 JST 再実行開始

軽量11群合格後、実装0fba7c6/実行固定d9fda7eでdefence-ai261 v1/kernel139117133へPOST一度。
実4セル・Pythonカーネル指定・CPU/Private/offline/image/Input226 v1＋新版Dataset v1をGET照合してrunning。
監視28282/caffeinate28283で初回2戦の全原本回収合格後に青2戦を自動起動する。
検証済み0/4・性能0、旧260の失敗は保持。最新状態はwatch_state.jsonと各recovery_report.jsonを参照。

2026-10-17。旧260の失敗原本をc8f1d61へ保存してから、この別ディレクトリへ実装を複製。
変更はPython kernelspec/language_infoの追加とその欠損拒否検査。比較器/adapterのnative helper7ファイル、4カード/seed26101800、元Policy/NN/重み、CPU/offline/3秒/RSS7.5GiBは保持する。

軽量11群を実行し、Notebook2本の4セルとPythonカーネル情報を検査する。
新slugのv1で赤2戦を開始し、API全原本検査合格後にだけ青2戦を起動する。旧版の再POSTや失敗試合の加算なし。
実行先/最新状態は各jobのexecution.json・recovery_report.jsonとwatch_state.jsonを参照。
GPU学習/性能比較/投稿へ進まない。実GPU生成ループと新版A/B学習ランチャーは別途必要。
