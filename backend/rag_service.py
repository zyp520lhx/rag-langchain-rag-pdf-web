from pathlib import Path
from typing import Any

from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend.config import Settings
from backend.pdf_utils import load_pdfs_as_documents


ACADEMIC_SEPARATORS = [
    "\nAbstract",
    "\n摘要",
    "\nIntroduction",
    "\n引言",
    "\nRelated Work",
    "\nMethod",
    "\nMethods",
    "\nExperiment",
    "\nExperiments",
    "\nConclusion",
    "\nReferences",
    "\n\n",
    "\n",
    ". ",
    "。 ",
    " ",
    "",
]


SYSTEM_PROMPT = """你是研究生论文文献阅读助手。
你必须严格只依据用户上传论文中检索到的片段回答问题。
如果检索片段没有足够依据，请明确回答“上传论文中未找到相关依据”，不要使用外部知识，不要编造。
回答应适合学术文献整理：结构清晰、引用论文名和页码；涉及方法、数据、结论时尽量分点列出。
"""

QA_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        (
            "human",
            """问题：{question}

检索到的论文片段：
{context}

请基于以上片段回答。若依据不足，请直接说明。""",
        ),
    ]
)


class PaperRagService:
    """RAG service for academic PDF ingestion and grounded QA."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
        self.vectorstore = self._create_vectorstore()

    def _create_vectorstore(self) -> Chroma:
        return Chroma(
            collection_name=self.settings.collection_name,
            embedding_function=self.embeddings,
            persist_directory=str(self.settings.chroma_path),
        )

    def _create_llm(self):
        if self.settings.llm_provider == "ollama":
            return ChatOllama(
                model=self.settings.ollama_model,
                base_url=self.settings.ollama_base_url,
                temperature=0.1,
            )

        if not self.settings.openai_api_key:
            raise ValueError("LLM_PROVIDER=openai 时必须配置 OPENAI_API_KEY")

        kwargs: dict[str, Any] = {
            "model": self.settings.openai_model,
            "api_key": self.settings.openai_api_key,
            "temperature": 0.1,
        }
        if self.settings.openai_base_url:
            kwargs["base_url"] = self.settings.openai_base_url
        return ChatOpenAI(**kwargs)

    def split_documents(self, documents: list[Document]) -> list[Document]:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
            separators=ACADEMIC_SEPARATORS,
            keep_separator=True,
        )
        return splitter.split_documents(documents)

    def ingest_pdfs(self, pdf_paths: list[Path]) -> dict[str, Any]:
        page_documents = load_pdfs_as_documents(pdf_paths)
        if not page_documents:
            return {
                "pages": 0,
                "chunks": 0,
                "message": "未能从 PDF 中提取到文本，可能是扫描版 PDF 或文件为空。",
            }

        chunks = self.split_documents(page_documents)
        self.vectorstore.add_documents(chunks)
        return {
            "pages": len(page_documents),
            "chunks": len(chunks),
            "message": "论文已上传并完成向量索引。",
        }

    def ask(self, question: str) -> dict[str, Any]:
        retriever = self.vectorstore.as_retriever(
            search_kwargs={"k": self.settings.retriever_top_k}
        )
        docs = retriever.invoke(question)

        if not docs:
            return {
                "answer": "上传论文中未找到相关依据。请先上传论文，或换一个与论文内容更相关的问题。",
                "sources": [],
            }

        context = self._format_context(docs)
        chain = (
            {
                "context": lambda _: context,
                "question": RunnablePassthrough(),
            }
            | QA_PROMPT
            | self._create_llm()
            | StrOutputParser()
        )
        answer = chain.invoke(question)

        return {
            "answer": answer,
            "sources": self._format_sources(docs),
        }

    def clear(self) -> None:
        self.vectorstore.delete_collection()
        self.vectorstore = self._create_vectorstore()

    @staticmethod
    def _format_context(docs: list[Document]) -> str:  #把检索到的文档片段格式化成 prompt 里的上下文
        blocks = []
        for index, doc in enumerate(docs, start=1):
            source = doc.metadata.get("source", "unknown")
            page = doc.metadata.get("page", "unknown")
            blocks.append(
                f"[片段 {index} | 论文: {source} | 页码: {page}]\n{doc.page_content}"
            )
        return "\n\n".join(blocks)

    @staticmethod
    def _format_sources(docs: list[Document]) -> list[dict[str, Any]]:  #去重并整理引用来源，返回给前端展示。
        seen: set[tuple[str, Any]] = set()
        sources: list[dict[str, Any]] = []
        for doc in docs:
            source = doc.metadata.get("source", "unknown")
            page = doc.metadata.get("page", "unknown")
            key = (source, page)
            if key in seen:
                continue
            seen.add(key)
            sources.append(
                {
                    "source": source,
                    "page": page,
                    "preview": doc.page_content[:220],
                }
            )
        return sources
