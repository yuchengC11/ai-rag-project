# -*- coding: utf-8 -*-
"""遍历 markdown/ 目录，切分、embedding 并写入 Chroma。可重复运行（重建整个集合）。"""
import sys

sys.path.insert(0, "src")
import chromadb

from rag_core import CHROMA_DIR, COLLECTION, build_chunks, embed_texts, get_collection


def main():
    chunks = build_chunks()
    print(f"共切分 {len(chunks)} 块")

    if not chunks:
        print("没有切到任何内容，请检查 markdown/ 目录")
        return

    # 旧库是默认 384 维 embedding 建的，删掉整个集合重建，避免维度冲突
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    try:
        client.delete_collection(COLLECTION)
        print("已删除旧集合")
    except Exception:
        pass
    col = get_collection()

    ids = [f"chunk-{i:05d}" for i in range(len(chunks))]
    embeddings = embed_texts([c["text"] for c in chunks])
    print(f"embedding 完成（{len(embeddings)} 条），写入向量库...")

    batch = 100
    for i in range(0, len(chunks), batch):
        col.add(
            ids=ids[i:i + batch],
            documents=[c["text"] for c in chunks[i:i + batch]],
            embeddings=embeddings[i:i + batch],
            metadatas=[c["meta"] for c in chunks[i:i + batch]],
        )
        print(f"  已写入 {min(i + batch, len(chunks))}/{len(chunks)}")

    print(f"完成，当前文档数：{col.count()}")


if __name__ == "__main__":
    main()
