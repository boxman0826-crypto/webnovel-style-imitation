"""公共工具：读取编码不明的 txt、清洗平台噪音、切分章节、切分段落。

只依赖 Python 标准库。
"""
import re
from pathlib import Path

# 章节标题：第12章 / 第十二章 / 第12回 ...；标题与正文可能在同一行（以 Tab 分隔）
CHAPTER_RE = re.compile(
    r'^[ \t\u3000]*(第[0-9一二三四五六七八九十百千零〇两]+[章节回][^\n\t]*)(?:\t|$)', re.M)

# 常见的平台噪音：整理者署名、免责声明、求票话术、导出残留
NOISE_LINE = re.compile(
    r'(为您整理|如有冒犯|本书由|更多精彩|求推荐|求月票|求票|求收藏|点收藏|投票|加更|么么哒|'
    r'试读|二十四小时内删除|支持正版|本作品来自互联网|content_num|https?://|www\.)')

# 只含分隔符的行（场景切换标记，如 ** 、 ——— 、 ***）
BREAK_LINE = re.compile(r'^[\*\-=_—~·#\s]+$')


def decode(raw: bytes) -> str:
    """按 BOM -> UTF-8 -> GB18030 的顺序解码。"""
    if raw[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return raw.decode('utf-16')
    for enc in ('utf-8-sig', 'gb18030'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode('utf-8', errors='replace')


def read_text(path) -> str:
    return decode(Path(path).read_bytes()).replace('\r', '')


def clean_paragraphs(body: str, strip_regex: str = ''):
    """把一章正文切成段落列表，丢掉噪音行和分隔行。

    strip_regex：额外要删除的文字（例如某平台固定的章末署名）。
    """
    extra = re.compile(strip_regex) if strip_regex else None
    out = []
    for line in body.split('\n'):
        line = line.strip().replace('\u3000', '')
        if extra:
            line = extra.sub('', line).strip()
        if not line or BREAK_LINE.match(line):
            continue
        if len(line) <= 80 and NOISE_LINE.search(line):
            continue
        if line.startswith(',content'):
            continue
        out.append(line)
    return out


def split_chapters(text: str, min_chars: int = 300, strip_regex: str = ''):
    """返回 [(章名, [段落...]), ...]。找不到章标题时，整本当作一章。

    过短的"章"（如目录里重复出现的标题）会被丢弃。
    """
    parts = CHAPTER_RE.split(text)
    if len(parts) < 3:
        paras = clean_paragraphs(text, strip_regex)
        return [('', paras)]
    titles, bodies = parts[1::2], parts[2::2]
    chapters = []
    for title, body in zip(titles, bodies):
        body = body.lstrip('\t" \n').rstrip('" \n')
        paras = clean_paragraphs(body, strip_regex)
        if sum(len(p) for p in paras) >= min_chars:
            chapters.append((title.strip(), paras))
    return chapters


def chapter_title_text(title: str) -> str:
    """去掉“第X章”前缀，只留标题文字。"""
    return re.sub(r'^第[0-9一二三四五六七八九十百千零〇两]+[章节回]\s*', '', title).strip()
