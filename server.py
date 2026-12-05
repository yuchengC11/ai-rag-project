# -*- coding: utf-8 -*-
"""RAG 问答后端服务。启动：python server.py  （默认 8000 端口）
前端通过 /api/ask 提问，返回答案与来源章节。
"""
import sys

sys.path.insert(0, "src")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from chat import ask

app = FastAPI(title="MatePad 说明书 RAG 问答")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/ask")
def ask_api(req: AskRequest):
    question = req.question.strip()
    if not question:
        return {"answer": "请输入问题", "sources": []}
    answer, sources = ask(question, debug=False)
    return {"answer": answer, "sources": sources}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
