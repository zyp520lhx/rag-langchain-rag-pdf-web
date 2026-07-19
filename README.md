# 研究生论文文献 LangChain RAG 系统

一个轻量、可本地运行的学术 PDF 论文问答系统。支持批量上传论文、论文内容检索问答、关键信息提取和清空文档。

## 技术栈

- 后端：Python、FastAPI、LangChain、Chroma、PyPDF2
- 前端：原生 HTML/CSS/JavaScript
- 大模型：默认支持本地 Ollama，也支持 OpenAI 兼容 API
- 向量模型：本地 `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`

## 项目结构

```text
rag-langchain-rag-pdf-1-web/
  backend/
    __init__.py
    config.py
    main.py
    pdf_utils.py
    rag_service.py
  frontend/
    index.html
    style.css
    app.js
  data/
    uploads/      # 运行时自动创建
    chroma/       # 运行时自动创建
  .env.example
  requirements.txt
  README.md
```

## 安装依赖

Windows 可以直接执行：

```bat
install.bat
```

也可以手动执行：

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

macOS/Linux：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 配置大模型

复制配置文件：

```bat
copy .env.example .env
```

默认使用本地 Ollama：

```bash
ollama pull qwen2.5:7b
ollama serve
```

如需使用在线 OpenAI 兼容 API，请在 `.env` 中修改：

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
OPENAI_BASE_URL=
```

`OPENAI_BASE_URL` 可以留空；如果使用第三方 OpenAI 兼容服务，再填写对应地址。

## 启动系统

Windows 可以直接执行：

```bat
start.bat
```

也可以手动执行：

```bat
.venv\Scripts\activate
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

浏览器打开：

```text
http://127.0.0.1:8000
```

## 使用教程

1. 点击页面左侧上传区，选择一个或多个 PDF 论文。
2. 上传完成后，文件列表会显示已入库论文。
3. 在右侧输入问题，例如：
   - “这几篇论文的研究问题分别是什么？”
   - “提取论文的方法、数据集、实验指标和主要结论。”
   - “作者如何定义核心概念？”
4. 点击“提问”，系统只会基于已上传论文内容回答。
5. 如果论文中没有相关内容，系统会说明找不到依据。
6. 点击“清空文档”可以删除已上传 PDF，并清空本地 Chroma 向量库。

## API 说明

- `POST /api/upload`：批量上传 PDF 并建立向量索引
- `POST /api/ask`：基于论文内容问答
- `GET /api/documents`：查看已上传论文列表
- `DELETE /api/documents`：清空上传文件和向量库
- `GET /api/health`：健康检查

## 注意事项

- 首次启动会下载本地 embedding 模型，需要联网。
- 扫描版 PDF 如果没有文字层，PyPDF2 无法提取文本，需要先 OCR。
- 为减少幻觉，提示词会要求模型只依据检索到的论文片段回答。
