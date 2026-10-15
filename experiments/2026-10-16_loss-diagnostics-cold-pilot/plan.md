# Phase1の最初の初回通常/記録1対

ユーザーの「最初の通常／記録1対をKaggleで実行・回収」に対応する。
対象は実装523938cのjob01、L50対BenchMark Red、seed26101501。
同じNotebookの隣接fresh processでreference→recordedを実行し、各1回のenv.stepまでを採取する。
完走0、性能標本0。後続job02以降は今回の起動範囲に含めない。

`execution.json`に事前確認で選んだ未使用slug defence-ai250、版1、Notebook/campaign SHAを固定した。
指定image/CPU4/Python3.10/Private/offline、3秒/7.5 GiB、初回model loadあり、warmupなしを維持する。
Input226 v1と新版Dataset v1の状態/実版をAPI GETで確認済み。
CPUは5本並列可能というユーザー報告を受領したが、この対は同CPU検査のため1本内で順次実行する。

元Notebookは再生成/変更しない。POSTはlockで一度だけ、受理不明でも再POSTしない。
GETで実保存4セル/image/CPU/offline/Input参照と版1を照合し、終了まで監視する。
保存版の全原本を既存fetch_kernelのGET経路で回収し、workerの厳密比較と全SHAを独立照合する。
失敗版も全原本を回収し、後続を開始せず、改善/非干渉/制限合格と解釈しない。

実行操作は `launch.py preflight|push|status|recover`。
今回のlauncherは上記job01専用で、後続の自動起動機能を持たない。
