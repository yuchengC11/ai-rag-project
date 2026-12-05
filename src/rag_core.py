# -*- coding: utf-8 -*-
"""RAG 核心模块：embedding、切分、检索。供 build_index.py / chat.py 共用。"""
import os
import re
from pathlib import Path

import chromadb
import dashscope
from dotenv import load_dotenv

load_dotenv()
dashscope.api_key = os.getenv("DASHSCOPE_API_KEY")

BASE_DIR = Path(__file__).resolve().parent.parent
MD_DIR = BASE_DIR / "markdown"
CHROMA_DIR = str(BASE_DIR / "chroma_db")
COLLECTION = "matepad"

EMBED_MODEL = "text-embedding-v4"
EMBED_DIM = 1024
LLM_MODEL = "qwen-plus"

# 切分参数
MAX_CHUNK = 700      # 每块目标最大字数
MIN_CHUNK = 80       # 小于该字数的块尝试与相邻块合并
OVERLAP = 80         # 硬切分时的重叠字数


# ---------------- embedding ----------------

def embed_texts(texts):
    """批量 embedding，内部自动分批（DashScope 单次最多 25 条）。"""
    embeddings = []
    batch = 10
    for i in range(0, len(texts), batch):
        part = texts[i:i + batch]
        resp = dashscope.TextEmbedding.call(
            model=EMBED_MODEL, input=part, dimension=EMBED_DIM,
        )
        if not resp or not resp.get("output") or not resp["output"].get("embeddings"):
            raise RuntimeError(f"embedding 失败（第 {i} 批）：{resp}")
        embeddings.extend(e["embedding"] for e in resp["output"]["embeddings"])
    return embeddings


def get_collection():
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    return client.get_or_create_collection(
        name=COLLECTION, metadata={"hnsw:space": "cosine"},
    )


# ---------------- 文档切分 ----------------

def iter_markdown_files():
    for p in sorted(MD_DIR.rglob("*.md")):
        if p.name == "README.md":
            continue
        yield p


def split_long_text(text, max_len=MAX_CHUNK, overlap=OVERLAP):
    """对超长段落按句子硬切分，带重叠。"""
    sentences = re.split(r"(?<=[。！？；\n])", text)
    chunks, buf = [], ""
    for s in sentences:
        if buf and len(buf) + len(s) > max_len:
            chunks.append(buf.strip())
            buf = buf[-overlap:] + s if overlap < len(buf) else s
        else:
            buf += s
    if buf.strip():
        chunks.append(buf.strip())
    return chunks


def chunk_file(path: Path):
    """按标题层级把 md 文件切成块，返回 [{text, meta}]。"""
    rel = path.relative_to(MD_DIR).as_posix()
    chapter = rel.split("/")[0]          # 如 01-基础使用
    section = re.sub(r"^\d+-", "", path.stem)

    lines = path.read_text(encoding="utf-8").splitlines()
    blocks, heading, body = [], None, []

    def flush():
        if heading is not None or body:
            blocks.append((heading or "", "\n".join(body).strip()))

    for ln in lines:
        m = re.match(r"^(#{1,4})\s+(.*)", ln)
        if m:
            flush()
            heading, body = m.group(2).strip(), []
        else:
            body.append(ln)
    flush()

    chunks = []
    for heading, text in blocks:
        if not text:
            continue
        breadcrumb = f"{chapter.split('-', 1)[-1]} > {section}" + (f" > {heading}" if heading else "")
        parts = (
            [text] if len(text) <= MAX_CHUNK
            else split_long_text(text)
        )
        for pi, part in enumerate(parts):
            if len(part) < MIN_CHUNK and chunks and pi == 0 and len(chunks[-1]["text"]) + len(part) < MAX_CHUNK:
                # 小块并入上一块
                chunks[-1]["text"] += "\n" + part
                continue
            chunks.append({
                "text": f"【{breadcrumb}】\n{part}",
                "meta": {
                    "source": rel,
                    "chapter": chapter,
                    "section": section,
                    "heading": heading,
                },
            })
    return chunks


def build_chunks():
    all_chunks = []
    for p in iter_markdown_files():
        cs = chunk_file(p)
        all_chunks.extend(cs)
    return all_chunks


# ---------------- 检索 ----------------

def retrieve(question, k=4):
    col = get_collection()
    emb = embed_texts([question])[0]
    res = col.query(
        query_embeddings=[emb], n_results=k,
        include=["documents", "metadatas", "distances"],
    )
    hits = []
    for doc, meta, dist in zip(
        res["documents"][0], res["metadatas"][0], res["distances"][0],
    ):
        hits.append({"text": doc, "meta": meta, "distance": dist})
    return hits
