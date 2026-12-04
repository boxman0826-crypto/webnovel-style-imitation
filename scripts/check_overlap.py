#!/usr/bin/env python3
"""仿写查重：检查草稿里有没有和样本原文"连续相同"的片段。

用法：
    python scripts/check_overlap.py draft.txt source1.txt [source2.txt ...]
    python scripts/check_overlap.py draft.txt source.txt --n 12 --min-run 16

原理：把草稿和原文都去掉标点、空白，只保留汉字/字母/数字，然后找连续相同的片段。
这样即使只是改了标点或换了行，照搬的句子也会被发现。

--n        用多少个连续字符作为比对单位（默认 12；调小更敏感，但会多报常用短语）
--min-run  只报告长度不小于这个值的连续重合片段（默认 16）

通过标准（建议）：没有任何 ≥ 20 字的连续重合；总重合比例低于 3%。
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import read_text  # noqa: E402

KEEP = re.compile(r'[^\u4e00-\u9fffA-Za-z0-9]')


def normalize(text: str) -> str:
    return KEEP.sub('', text)


def find_runs(draft: str, source: str, n: int):
    """返回草稿中被 source 覆盖的位置标记（bytearray）。"""
    # 草稿一般比原文短得多，所以把草稿的片段放进字典，再扫描原文
    shingles = {}
    for i in range(len(draft) - n + 1):
        shingles.setdefault(draft[i:i + n], []).append(i)
    covered = bytearray(len(draft))
    for j in range(len(source) - n + 1):
        hit = shingles.get(source[j:j + n])
        if hit:
            for i in hit:
                covered[i:i + n] = b'\x01' * n
    return covered


def runs_from_mask(mask: bytearray, min_run: int):
    out, start = [], None
    for i, v in enumerate(mask):
        if v and start is None:
            start = i
        elif not v and start is not None:
            if i - start >= min_run:
                out.append((start, i))
            start = None
    if start is not None and len(mask) - start >= min_run:
        out.append((start, len(mask)))
    return out


def main():
    ap = argparse.ArgumentParser(description='仿写查重')
    ap.add_argument('draft')
    ap.add_argument('sources', nargs='+')
    ap.add_argument('--n', type=int, default=12)
    ap.add_argument('--min-run', type=int, default=16)
    a = ap.parse_args()

    draft = normalize(read_text(a.draft))
    if len(draft) < a.n:
        print('草稿太短，无法比对。')
        return 0
    total_cover = bytearray(len(draft))
    findings = []
    for s in a.sources:
        src = normalize(read_text(s))
        mask = find_runs(draft, src, a.n)
        for i, v in enumerate(mask):
            if v:
                total_cover[i] = 1
        for (x, y) in runs_from_mask(mask, a.min_run):
            findings.append((y - x, Path(s).name, draft[x:y]))

    ratio = sum(total_cover) / len(draft) * 100
    print(f'草稿有效字数：{len(draft)}；与原文连续重合的字数占比：{ratio:.1f}%')
    if not findings:
        print(f'未发现 ≥{a.min_run} 字的连续重合片段。')
        return 0
    findings.sort(reverse=True)
    print(f'发现 {len(findings)} 处 ≥{a.min_run} 字的连续重合（已去标点，显示前 60 字）：')
    for length, name, snippet in findings[:20]:
        print(f'  [{length} 字] 来自 {name}：{snippet[:60]}')
    return 1


if __name__ == '__main__':
    sys.exit(main())
