"""通常Tensorの整数サイズ検査だけを、Policy.stepの間に限り短縮する。"""
import ast
import hashlib
import inspect
import textwrap

EXPECTED_AST_SHA256 = '1c2442991bb9d6f1c57d3c4c30a2d5116562128c5975bfca9f0ea593c04bc144'


def source_hash(function):
    source = textwrap.dedent(inspect.getsource(function))
    return hashlib.sha256(ast.dump(ast.parse(source), include_attributes=False).encode()).hexdigest()


class StaticMaskScope:
    def __init__(self, functional, tensor_type):
        self.functional = functional
        self.original = functional._check_key_padding_mask
        self.source_sha256 = source_hash(self.original)
        if self.source_sha256 != EXPECTED_AST_SHA256:
            raise RuntimeError('確認済みのマスク検査実装と一致しません')
        self.previous = []
        self.static_calls = self.fallback_calls = self.entries = self.exits = 0

        def check(key_padding_mask, src_len, bsz):
            if type(key_padding_mask) is not tensor_type or type(src_len) is not int or type(bsz) is not int:
                self.fallback_calls += 1
                return self.original(key_padding_mask, src_len, bsz)
            batch = key_padding_mask.shape[0]
            if type(batch) is not int:
                self.fallback_calls += 1
                return self.original(key_padding_mask, src_len, bsz)
            # 順序も維持：batch不正ならwidthを読む前に同じエラーを返す。
            if batch != bsz:
                raise AssertionError(f'Expected key_padded_mask.shape[0] to be {bsz}, but got {batch}')
            width = key_padding_mask.shape[1]
            if type(width) is not int:
                self.fallback_calls += 1
                return self.original(key_padding_mask, src_len, bsz)
            if width != src_len:
                raise AssertionError(f'Expected key_padded_mask.shape[1] to be {src_len}, but got {width}')
            self.static_calls += 1

        self.checker = check

    def __enter__(self):
        previous = self.functional._check_key_padding_mask
        if previous is not self.original and previous is not self.checker:
            raise RuntimeError('マスク検査が別の処理に変更されています')
        self.previous.append(previous)
        self.functional._check_key_padding_mask = self.checker
        self.entries += 1
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.functional._check_key_padding_mask = self.previous.pop()
        self.exits += 1
        return False

    def evidence(self):
        return dict(source_sha256=self.source_sha256, static_calls=self.static_calls,
                    fallback_calls=self.fallback_calls, entries=self.entries, exits=self.exits,
                    restored=not self.previous and self.functional._check_key_padding_mask is self.original)
