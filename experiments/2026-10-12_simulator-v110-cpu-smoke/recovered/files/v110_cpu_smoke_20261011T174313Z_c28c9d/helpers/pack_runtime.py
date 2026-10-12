"""大きい圧縮処理をNotebookの時間監視下の子プロセスで行う。"""
from pathlib import Path
import sys
from artifacts import pack_runtime

if __name__ == '__main__':
    pack_runtime(Path(sys.argv[1]))
