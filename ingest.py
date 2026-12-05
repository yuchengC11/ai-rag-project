import chromadb
import dashscope
import os
from dotenv import load_dotenv

load_dotenv()
dashscope.api_key = os.getenv("DASHSCOPE_API_KEY")

client = chromadb.PersistentClient(path=r"d:\ai_project\chroma_db")

col = client.get_or_create_collection(
    name="matepad",
    metadata={"hnsw:space": "cosine"},
)

DOCS = [
    {"id": "matepad_screenshot", "text": "MatePad 截屏方法：同时按住电源键和音量下键。"},
    {"id": "matepad_power",    "text": "MatePad 开机：长按电源键，直到屏幕亮起。"},
]

texts = [d["text"] for d in DOCS]
ids   = [d["id"]   for d in DOCS]

resp = dashscope.TextEmbedding.call(
    model="text-embedding-v3", input=texts, dimension=1024
)
embeddings = [item["embedding"] for item in resp["output"]["embeddings"]]

col.add(ids=ids, documents=texts, embeddings=embeddings)
print("入库完成，文档数：", col.count())