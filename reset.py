# -*- coding: utf-8 -*-
"""清空 Chroma 中的 matepad 集合，回到空库状态。"""
import sys

sys.path.insert(0, "src")
from rag_core import get_collection

col = get_collection()
n = col.count()
col.delete(where={"source": {"$ne": ""}})
print(f"已清空 {n} 条，当前文档数：{col.count()}")
