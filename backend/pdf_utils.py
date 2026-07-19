from pathlib import Path
from typing import Iterable

from langchain_core.documents import Document
from PyPDF2 import PdfReader


def _normalize_text(text: str) -> str:
    """Clean common PDF extraction artifacts without destroying paper structure."""
    lines = []
    for raw_line in text.splitlines():
        line = " ".join(raw_line.strip().split())
        if line:
            lines.append(line)
    return "\n".join(lines)


def load_pdf_as_documents(pdf_path: Path) -> list[Document]:
    """Extract one LangChain Document per PDF page with useful metadata."""
    reader = PdfReader(str(pdf_path))
    documents: list[Document] = []

    for page_index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        cleaned = _normalize_text(text)
        if not cleaned:
            continue

        documents.append(
            Document(
                page_content=cleaned,
                metadata={
                    "source": pdf_path.name,
                    "file_path": str(pdf_path),
                    "page": page_index,
                    "total_pages": len(reader.pages),
                },
            )
        )

    return documents


def load_pdfs_as_documents(pdf_paths: Iterable[Path]) -> list[Document]:
    all_documents: list[Document] = []
    for pdf_path in pdf_paths:
        all_documents.extend(load_pdf_as_documents(pdf_path))
    return all_documents
