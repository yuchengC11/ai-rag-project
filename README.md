# MatePad 说明书 RAG 问答

基于《HUAWEI MatePad Air Z 用户指南》（HarmonyOS 7.0）的本地 RAG 问答项目。
PDF 按书签切成 Markdown，再切成小块做 embedding 存入 Chroma；
前端通过 FastAPI 提问，并标注来源章节。

## 项目结构

- `split_pdf.py`：PDF → `markdown/`，按书签切分。原始 PDF 未包含在仓库中。
- `markdown/`：切好的章节 Markdown。
- `src/rag_core.py`：切块、embedding、检索。当前 `EMBED_MODEL = "text-embedding-v4"`。
- `build_index.py`：重建 Chroma 索引，会先删除旧集合。
- `chat.py`：命令行问答。
- `server.py`：FastAPI 后端，端口 8000，接口 `/api/health`、`/api/ask`，文档 `/docs`。
- `web/`：React + Vite 前端，端口 5173，`/api` 代理到 8000。

## 本地运行

1. 创建虚拟环境：

   ```bash
   python -m venv venv
   ```

2. 安装依赖：

   ```bash
   venv\Scripts\pip.exe install -r requirements.txt
   cd web && npm install && cd ..
   ```

3. 在项目根目录新建 `.env`（**不要提交**）：

   ```text
   DASHSCOPE_API_KEY=你的百炼_API_Key
   ```

4. 重建索引（首次运行、换 key 或换 embedding 模型后必须执行）：

   ```bash
   venv\Scripts\python.exe build_index.py
   ```

5. 启动后端：

   ```bash
   venv\Scripts\python.exe server.py
   ```

6. 另开一个终端启动前端：

   ```bash
   cd web
   npm run dev
   ```

   打开 `http://localhost:5173`。

## 说明

- 免费额度是按模型独立计算的。`text-embedding-v3` 只有 50 万 Token，1062 块说明书容易用完，所以项目改用 `text-embedding-v4`（100 万 Token）。
- 访问 `http://127.0.0.1:8000/` 返回 404 是正常的，根路径没有定义；请用 `/docs` 或 `/api/health`。
- `chroma_db/`、`.env`、`venv/` 已加入 `.gitignore`，不会上传；克隆后必须本地重建索引。
- `data/` 中的原始 PDF 未包含在仓库里。如需重跑 `split_pdf.py`，请自行下载并放到 `data/`。
