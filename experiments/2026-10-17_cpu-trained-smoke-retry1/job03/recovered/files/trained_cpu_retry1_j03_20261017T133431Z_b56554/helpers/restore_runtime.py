"""復元も時間監視下の子プロセスで行う。ホストPython・標準ライブラリのみ。"""
import sys
from artifacts import read, unpack_runtime

if __name__ == '__main__':
    manifest = read(sys.argv[2])
    unpack_runtime(sys.argv[1], manifest['runtime_sha256'], manifest['system'])
