"""Document ingestion, text cleaning, metadata loading, and RecursiveCharacterTextSplitter chunking."""

import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from backend.app.config import settings


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hash of a file for incremental index reuse."""
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def clean_text(text: str) -> str:
    """Normalize whitespace and strip control characters while preserving paragraph breaks."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def extract_text_from_file(path: Path) -> str:
    """Load text from PDF, DOCX, Markdown, TXT, or CSV files."""
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        reader = PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]
        return clean_text("\n\n".join(pages))

    if suffix == ".docx":
        try:
            from docx import Document as DocxDocument

            doc = DocxDocument(str(path))
            parts = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        parts.append(row_text)
            return clean_text("\n\n".join(parts))
        except ImportError:
            with zipfile.ZipFile(str(path), "r") as zf:
                xml_bytes = zf.read("word/document.xml")
            root = ET.fromstring(xml_bytes)
            ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            parts = []
            for p in root.findall(".//w:p", ns):
                texts = [t.text for t in p.findall(".//w:t", ns) if t.text]
                if texts:
                    parts.append("".join(texts))
            return clean_text("\n\n".join(parts))

    if suffix in {".md", ".txt"}:
        return clean_text(path.read_text(encoding="utf-8", errors="replace"))

    if suffix == ".csv":
        with open(path, "r", encoding="utf-8", errors="replace", newline="") as f:
            reader = csv.reader(f)
            rows = list(reader)
        if not rows:
            return ""
        headers = rows[0]
        formatted_rows = []
        for row in rows[1:]:
            pairs = [f"{h}: {v}" for h, v in zip(headers, row)]
            formatted_rows.append(" | ".join(pairs))
        return clean_text("\n".join(formatted_rows))

    raise ValueError(f"Unsupported file format: {suffix}")


def load_metadata_manifest(metadata_path: Path | None = None) -> dict[str, dict[str, Any]]:
    """Load document metadata keyed by source filename."""
    path = metadata_path or settings.METADATA_PATH
    if not path.exists():
        return {}
    records = json.loads(path.read_text(encoding="utf-8"))
    return {item["source"]: item for item in records}


def save_metadata_manifest(records_by_source: dict[str, dict[str, Any]], metadata_path: Path | None = None) -> None:
    """Persist metadata manifest sorted by source filename."""
    path = metadata_path or settings.METADATA_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = [records_by_source[k] for k in sorted(records_by_source.keys())]
    path.write_text(json.dumps(ordered, indent=2), encoding="utf-8")


def load_single_document(file_path: Path, meta: dict[str, Any]) -> Document:
    """Load one file into a LangChain Document with full metadata."""
    text = extract_text_from_file(file_path)
    file_hash = sha256_file(file_path)
    doc_meta = {
        "source": file_path.name,
        "title": meta.get("title", file_path.stem.replace("_", " ").title()),
        "category": meta.get("category", "general"),
        "version": str(meta.get("version", "1.0")),
        "effective_date": str(meta.get("effective_date", "2026-01-01")),
        "access_level": meta.get("access_level", "employee"),
        "status": meta.get("status", "active"),
        "format": meta.get("format", file_path.suffix.lstrip(".").lower()),
        "file_hash": file_hash,
    }
    return Document(page_content=text, metadata=doc_meta)


def load_all_documents(
    dataset_dir: Path | None = None,
    metadata_path: Path | None = None,
) -> list[Document]:
    """Load all supported documents from the dataset directory with metadata."""
    d_dir = dataset_dir or settings.DATASET_DIR
    meta_map = load_metadata_manifest(metadata_path)
    docs: list[Document] = []

    if not d_dir.exists():
        return docs

    for path in sorted(d_dir.iterdir()):
        if path.is_file() and path.suffix.lower() in settings.ALLOWED_EXTENSIONS:
            meta = meta_map.get(path.name, {})
            docs.append(load_single_document(path, meta))

    return docs


def chunk_documents(
    documents: list[Document],
    chunk_size: int = settings.DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = settings.DEFAULT_CHUNK_OVERLAP,
) -> list[Document]:
    """Split documents using RecursiveCharacterTextSplitter and attach deterministic chunk IDs."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: list[Document] = []
    for doc in documents:
        split_docs = splitter.split_documents([doc])
        source = doc.metadata.get("source", "unknown")
        for idx, chunk in enumerate(split_docs):
            chunk_meta = dict(chunk.metadata)
            chunk_meta["chunk_index"] = idx
            chunk_meta["chunk_id"] = f"{source}::chunk_{idx:03d}"
            chunk.metadata = chunk_meta
            chunks.append(chunk)

    return chunks
