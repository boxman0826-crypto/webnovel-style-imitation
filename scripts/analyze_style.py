#!/usr/bin/env python3
"""网文风格统计：把一本（或多本）小说 txt 变成一组可对照的数字。

用法：
    python scripts/analyze_style.py book.txt
    python scripts/analyze_style.py a.txt b.txt c.txt --md report.md --json out/
    python scripts/analyze_style.py book.txt --names 陆娇,沈曜 --strip-regex "被金钱蒙蔽双眼的作者！?"

输出的指标都是"每千字/每万字/占比"，不同长度的书可以直接比较。
这些数字只能描述版面、句式、标点和词频；笑点、情绪层次、钩子设计需要再读原文。
"""
import argparse
import json
import re
import statistics as st
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import chapter_title_text, read_text, split_chapters  # noqa: E402

OPEN_Q = '“「'
QUOTE_RE = re.compile(r'[“「]([^”」]*)[”」]')

# 反映叙述习惯的标志词（每万字出现次数）。可用 --markers 追加。
DEFAULT_MARKERS = [
    '闻言', '见此', '听到这话', '不由', '忍不住', '下意识', '突然', '忽然', '竟然', '果然',
    '其实', '毕竟', '不过', '可是', '然而', '顿时', '瞬间', '当即',
    '就', '却', '便',
    '男人', '女人', '心里', '心中', '心头', '心口', '目光', '眸', '唇角', '蹙眉', '皱眉',
    '嗤笑', '冷笑', '轻笑', '沉默', '呼吸', '缓缓', '淡淡', '低声', '沉声',
]

# 常见的段首词（不是人名），用于自动识别人名时排除
OPENER_STOP = set(
    '听到 看着 不过 说完 见此 其实 虽然 但是 可是 然而 因为 所以 如今 现在 这时 此时 随后 '
    '而后 接着 突然 忽然 就在 众人 两人 他们 她们 我们 你们 大家 一个 一时 这个 那个 这样 '
    '如果 若是 只是 只见 然后 之后 以后 当时 当即 顿时 既然 而且 于是 说着 闻言 看到 想到 '
    '知道 这话 这些 那些 自己 没有 什么 怎么 不是 也是 还是 就是 而是 原来 原本 毕竟 不知 '
    '不由 许是 或许 也许 大概 似乎 好像 仿佛 果然 竟然 居然 难道 反正 这才 刚才 刚刚 此刻 '
    '过了 等到 直到 一直 同时 另外 此外 总之 至于 为了 由于 尽管 无论 只要 要是 即使 那男 '
    '男人 女人 女孩 男孩 老太 老爷 老头 少年 少女 夫人 姑娘 小姐 公子 那女 这男 这女'.split())


def detect_names(nondial_paras, top=10):
    """粗略识别人名：段首最常出现的 2 字词，去掉常见虚词/连接词。仅作参考，可用 --names 覆盖。"""
    c = Counter(p[:2] for p in nondial_paras if len(p) >= 2)
    floor = max(30, int(len(nondial_paras) * 0.002))
    names = [w for w, n in c.most_common(60) if n >= floor and w not in OPENER_STOP
             and w[0] not in '他她我你它这那' and re.fullmatch(r'[\u4e00-\u9fff]{2}', w)]
    return names[:top]


def pct(a, b):
    return round(a / b * 100, 1) if b else 0.0


def per(count, n, unit):
    return round(count / n * unit, 1) if n else 0.0


def end_type(p):
    if re.search(r'[？?][”」]?$', p):
        return 'question'
    if re.search(r'(…+|\.{3,})[”」]?$', p):
        return 'ellipsis'
    if re.search(r'[！!][”」]?$', p):
        return 'exclaim'
    if p[-1] in '”」':
        return 'quote_other'
    return 'narration'


def analyze(path, names=None, strip_regex='', extra_markers=None):
    text = read_text(path)
    chapters = split_chapters(text, strip_regex=strip_regex)
    paras = [p for _, ps in chapters for p in ps]
    full = ''.join(paras)
    n = len(full)
    r = {'file': Path(path).name, 'chars': n, 'chapters': len(chapters)}
    if n == 0:
        return r

    # 章长
    ch_len = [sum(len(p) for p in ps) for _, ps in chapters]
    r['chapter_len'] = {
        'mean': round(st.mean(ch_len)), 'median': round(st.median(ch_len)),
        'sd': round(st.pstdev(ch_len)), 'min': min(ch_len), 'max': max(ch_len)}

    # 段落
    pl = [len(p) for p in paras]
    r['paragraph'] = {
        'mean': round(st.mean(pl), 1), 'median': st.median(pl),
        'le15_pct': pct(sum(1 for x in pl if x <= 15), len(pl)),
        'ge80_pct': pct(sum(1 for x in pl if x >= 80), len(pl)),
        'ge150_pct': pct(sum(1 for x in pl if x >= 150), len(pl))}

    # 对话
    quotes = QUOTE_RE.findall(full)
    r['dialogue'] = {
        'char_ratio_pct': pct(sum(len(q) for q in quotes), n),
        'paragraph_start_quote_pct': pct(sum(1 for p in paras if p[0] in OPEN_Q), len(paras)),
        'colon_before_quote_per_k': per(len(re.findall(r'[：:][“「]', full)), n, 1000),
        'comma_before_quote_per_k': per(len(re.findall(r'[，,][“「]', full)), n, 1000)}

    # 叙述句长（去掉对话后）
    narr = QUOTE_RE.sub('', full)
    sl = [len(s) for s in re.split(r'[。！？!?…]+', narr) if s.strip()]
    r['narration_sentence'] = {'mean': round(st.mean(sl), 1), 'median': st.median(sl)}

    # 标点（每千字）
    r['punct_per_k'] = {
        'comma': per(full.count('，'), n, 1000), 'period': per(full.count('。'), n, 1000),
        'exclaim': per(full.count('！'), n, 1000), 'question': per(full.count('？'), n, 1000),
        'ellipsis': per(len(re.findall(r'…+', full)), n, 1000),
        'dash': per(len(re.findall(r'[—―]+', full)), n, 1000),
        'colon': per(full.count('：'), n, 1000), 'semicolon': per(full.count('；'), n, 1000)}

    # 段首主语：人名 / 他她 / 其他（环境、动作、连接词等）
    nondial = [p for p in paras if p[0] not in OPEN_Q]
    use_names = names or detect_names(nondial)
    start_name = sum(1 for p in nondial if p.startswith(tuple(use_names))) if use_names else 0
    start_pron = sum(1 for p in nondial if p[0] in '她他我')
    r['paragraph_subject'] = {
        'names_used': use_names,
        'start_with_name_pct': pct(start_name, len(nondial)),
        'start_with_pronoun_pct': pct(start_pron, len(nondial)),
        'other_pct': round(100 - pct(start_name, len(nondial)) - pct(start_pron, len(nondial)), 1)}

    # 章末
    ends = [ps[-1] for _, ps in chapters if ps]
    if len(chapters) > 1 and ends:
        c = Counter(end_type(e) for e in ends)
        r['chapter_end_pct'] = {k: pct(c.get(k, 0), len(ends)) for k in
                                ('quote_other', 'question', 'exclaim', 'ellipsis', 'narration')}
        r['chapter_end_pct']['ends_with_quote_total'] = pct(
            sum(1 for e in ends if e[-1] in '”」'), len(ends))
        r['chapter_end_pct']['short_le20'] = pct(sum(1 for e in ends if len(e) <= 20), len(ends))

    # 章名
    titles = [chapter_title_text(t) for t, _ in chapters if t]
    if titles:
        step = max(1, len(titles) // 12)
        r['titles'] = {
            'mean_len': round(st.mean(len(t) for t in titles), 1),
            'empty_pct': pct(sum(1 for t in titles if not t), len(titles)),
            'samples': titles[::step][:12]}

    # 标志词（每万字）
    markers = list(DEFAULT_MARKERS) + [m for m in (extra_markers or []) if m not in DEFAULT_MARKERS]
    r['markers_per_10k'] = {m: per(full.count(m), n, 10000) for m in markers}
    return r


def render_md(r):
    if r['chars'] == 0:
        return f"## {r['file']}\n\n（没有读到正文）\n"
    p, d, s, pu = r['paragraph'], r['dialogue'], r['narration_sentence'], r['punct_per_k']
    ps = r['paragraph_subject']
    L = [f"## {r['file']}", '',
         f"- 正文约 {r['chars']} 字，{r['chapters']} 章",
         f"- 章均 {r['chapter_len']['mean']} 字（中位 {r['chapter_len']['median']}，"
         f"范围 {r['chapter_len']['min']}–{r['chapter_len']['max']}，标准差 {r['chapter_len']['sd']}）",
         f"- 段落：中位 {p['median']} 字，≤15 字的超短段占 {p['le15_pct']}%，≥80 字的长段占 {p['ge80_pct']}%",
         f"- 对话：引号内文字占 {d['char_ratio_pct']}%，以引号开头的段落占 {d['paragraph_start_quote_pct']}%",
         f"- 引出对话的标点（每千字）：冒号 {d['colon_before_quote_per_k']} / 逗号 {d['comma_before_quote_per_k']}",
         f"- 叙述句：均长 {s['mean']} 字（中位 {s['median']}）",
         f"- 标点（每千字）：逗号 {pu['comma']}，句号 {pu['period']}，感叹号 {pu['exclaim']}，"
         f"问号 {pu['question']}，省略号 {pu['ellipsis']}，破折号 {pu['dash']}",
         f"- 非对话段首：人名 {ps['start_with_name_pct']}% / 他她我 {ps['start_with_pronoun_pct']}% / "
         f"其他 {ps['other_pct']}%（识别到的人名：{'、'.join(ps['names_used']) or '无'}）"]
    if 'chapter_end_pct' in r:
        e = r['chapter_end_pct']
        L.append(f"- 章末：以引号收尾 {e['ends_with_quote_total']}%；问句 {e['question']}%；"
                 f"感叹句 {e['exclaim']}%；省略号 {e['ellipsis']}%；单行≤20字 {e['short_le20']}%")
    if 'titles' in r:
        t = r['titles']
        L.append(f"- 章名：均长 {t['mean_len']} 字；示例：{' | '.join(t['samples'][:8])}")
    top = sorted(((m, v) for m, v in r['markers_per_10k'].items() if v >= 1.0),
                 key=lambda x: -x[1])[:16]
    L += ['', '高频标志词（每万字）：' + '，'.join(f'{m} {v}' for m, v in top)]
    return '\n'.join(L) + '\n'


def render_table(results):
    head = '| 文件 | 字数 | 章数 | 章均字数 | 中位段长 | 超短段% | 对话% | 叙述句长 | 感叹号/千字 |\n|---|---|---|---|---|---|---|---|---|\n'
    rows = []
    for r in results:
        if r['chars'] == 0:
            continue
        rows.append(f"| {r['file'][:24]} | {r['chars']} | {r['chapters']} | {r['chapter_len']['mean']} | "
                    f"{r['paragraph']['median']} | {r['paragraph']['le15_pct']} | "
                    f"{r['dialogue']['char_ratio_pct']} | {r['narration_sentence']['mean']} | "
                    f"{r['punct_per_k']['exclaim']} |")
    return head + '\n'.join(rows) + '\n'


def main():
    ap = argparse.ArgumentParser(description='网文风格统计')
    ap.add_argument('paths', nargs='+', help='小说 txt 文件（可多个）')
    ap.add_argument('--names', default='', help='主要人名，逗号分隔；不填则自动粗略识别')
    ap.add_argument('--strip-regex', default='', help='需要额外删除的固定文字（正则）')
    ap.add_argument('--markers', default='', help='追加的标志词，逗号分隔')
    ap.add_argument('--json', default='', help='JSON 输出路径（多个文件时请给目录）')
    ap.add_argument('--md', default='', help='Markdown 报告输出路径')
    a = ap.parse_args()

    names = [x for x in a.names.split(',') if x]
    extra = [x for x in a.markers.split(',') if x]
    results = [analyze(p, names or None, a.strip_regex, extra) for p in a.paths]

    md = ''
    if len(results) > 1:
        md += '# 对照表\n\n' + render_table(results) + '\n'
    md += '\n'.join(render_md(r) for r in results)
    print(md)

    if a.md:
        Path(a.md).write_text(md, encoding='utf-8')
    if a.json:
        out = Path(a.json)
        if len(results) == 1 and out.suffix == '.json':
            out.write_text(json.dumps(results[0], ensure_ascii=False, indent=2), encoding='utf-8')
        else:
            out.mkdir(parents=True, exist_ok=True)
            for r in results:
                (out / (Path(r['file']).stem + '.json')).write_text(
                    json.dumps(r, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
