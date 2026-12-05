# -*- coding: utf-8 -*-
"""按书签章节将华为平板用户指南 PDF 切分为 Markdown 文件。
层级：顶层章(depth0) -> 文件夹；节(depth1) -> .md 文件；小节(depth>=2) -> 文件内标题。
同一页上两个节共享时，按标题行做行级切分，避免内容重复/丢失。
"""
import os
import re
import unicodedata
from collections.abc import Iterable

from pypdf import PdfReader

PDF = r"data\HUAWEI MatePad Air Z 用户指南-(AST-W00&W10,HarmonyOS 7.0_01,zh-cn).pdf"
OUT = "markdown"
SKIP_TOP = {"用户指南", "目  录", "目录"}
FOOTER_MARKERS = ("配图仅供参考，请以产品实际为准。",)

reader = PdfReader(PDF)
n_pages = len(reader.pages)


def norm(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", s)).strip()


def page_lines(i, chapter_title):
    """提取一页文本，返回清理后的行列表。"""
    try:
        t = reader.pages[i].extract_text() or ""
    except Exception:
        t = ""
    lines = []
    for ln in t.splitlines():
        s = ln.strip()
        if not s or s in FOOTER_MARKERS:
            continue
        lines.append(s)
    while lines and re.fullmatch(r"\d{1,3}", lines[-1]):
        lines.pop()
    if chapter_title and lines and norm(lines[-1]) == chapter_title:
        lines.pop()
    return lines


# ---- 展平书签 ----
def dest_page(item):
    """兼容不同版本 pypdf 的目的地页码查询。"""
    for meth in ("get_destination_page_number", "getDestinationPageNumber"):
        fn = getattr(reader, meth, None)
        if fn is None:
            continue
        try:
            return fn(item)
        except Exception:
            continue
    return None


def flatten(outline, depth=0, acc=None):
    """递归展平书签。不依赖 isinstance(item, list)：
    有 .title 属性的是叶子节点，其余可迭代对象视为子层级（兼容 Outline/List 等类型）。"""
    if acc is None:
        acc = []
    for item in outline:
        if hasattr(item, "title"):
            pg = dest_page(item)
            title = (item.title or "").strip()
            if title:
                acc.append([title, pg, depth])
        elif isinstance(item, Iterable) and not isinstance(item, (str, bytes)):
            flatten(item, depth + 1, acc)
    return acc


items = flatten(reader.outline)
chapters = [it for it in items if it[2] == 0 and it[0] not in SKIP_TOP]
print("chapters:", [(c[0], c[1]) for c in chapters])

os.makedirs(OUT, exist_ok=True)


def safe_name(s):
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r'[\\/:*?"<>|\r\n]+', "", s).strip().rstrip(".")
    return s[:60] or "untitled"


def node_end(node, following, hard_end):
    """node 的结束页 = following 中第一个层级不更深且起始页更大的节点，否则 hard_end。"""
    start, depth = node[1], node[2]
    for it in following:
        if it[2] <= depth and it[1] is not None and it[1] > start:
            return it[1]
    return hard_end


index_entries = []

for ci, ch in enumerate(chapters, 1):
    ch_title, ch_page = ch[0], ch[1]
    ch_end = n_pages
    for it in items[items.index(ch) + 1:]:
        if it[2] == 0 and it[1] is not None:
            ch_end = it[1]
            break
    sub = [it for it in items[items.index(ch) + 1:] if it[2] >= 1 and it[1] is not None and it[1] < ch_end]
    sections = [it for it in sub if it[2] == 1]
    folder = os.path.join(OUT, f"{ci:02d}-{safe_name(ch_title)}")
    os.makedirs(folder, exist_ok=True)

    for si, sec in enumerate(sections):
        sec_title, sec_page = sec[0], sec[1]
        rest = sub[sub.index(sec) + 1:]
        s_end = node_end(sec, rest, ch_end)
        children = [it for it in rest if it[1] < s_end]

        # 同页相邻节：前一行节共享本页时在自身标题处开头，后一行节共享本页时在其标题处截尾
        leading_sec = sections[si - 1] if si > 0 and sections[si - 1][1] == sec_page else None
        trailing_sec = sections[si + 1] if si + 1 < len(sections) and sections[si + 1][1] == sec_page else None

        def cut_lines(lines, title, keep_after):
            """在标题行（跳过行 0 的页眉）处切分；keep_after=True 保留标题及之后，否则保留之前。"""
            tgt = norm(title)
            for j in range(1, len(lines)):
                if norm(lines[j]) == tgt:
                    return lines[j:] if keep_after else lines[:j]
            return lines

        def get_pages(from_p, to_p, apply_boundary=True):
            blocks = []
            for p in range(from_p, to_p):
                lines = page_lines(p, ch_title)
                if apply_boundary and p == from_p:
                    if leading_sec:
                        lines = cut_lines(lines, sec_title, keep_after=True)
                    if trailing_sec:
                        lines = cut_lines(lines, trailing_sec[0], keep_after=False)
                if lines:
                    blocks.append("\n".join(lines))
            return blocks

        md = [f"# {sec_title}", ""]
        if children:
            for k, child in enumerate(children):
                c_start = child[1]
                if k == 0:
                    for b in get_pages(sec_page, c_start):
                        md.append(b)
                        md.append("")
                c_end = node_end(child, children[k + 1:], s_end)
                level = min(child[2], 4)
                md.append(f"{'#' * level} {child[0]}")
                md.append("")
                for b in get_pages(c_start, c_end, apply_boundary=False):
                    md.append(b)
                    md.append("")
        else:
            for b in get_pages(sec_page, s_end):
                md.append(b)
                md.append("")

        fname = f"{si + 1:02d}-{safe_name(sec_title)}.md"
        with open(os.path.join(folder, fname), "w", encoding="utf-8") as f:
            f.write("\n".join(md).rstrip() + "\n")
        index_entries.append((ch_title, f"{os.path.basename(folder)}/{fname}", sec_title))
        print(f"wrote {folder}/{fname}  pages {sec_page}-{s_end-1}")

# ---- 生成 README 索引 ----
with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as f:
    f.write("# HUAWEI MatePad Air Z 用户指南（目录）\n\n")
    f.write("> AST-W00/W10 · HarmonyOS 7.0 · 按书签章节切分\n\n")
    cur = None
    for ch, path, sec in index_entries:
        if ch != cur:
            f.write(f"\n## {ch}\n\n")
            cur = ch
        f.write(f"- [{sec}]({path})\n")
print("done. total files:", len(index_entries))
