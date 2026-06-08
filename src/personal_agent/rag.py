from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from .paths import DATA_DIR, ensure_project_dirs


DEFAULT_CHUNK_SIZE = 900
DEFAULT_OVERLAP = 150
DEFAULT_TOP_K = 4
DEFAULT_EMBED_MODEL = "text-embedding-3-small"
DEFAULT_LLM_MODEL = "gpt-5.5"
CHROMA_PATH = DATA_DIR / "chroma"
COLLECTION_NAME = "personal_agent_rag"
SUPPORTED_SUFFIXES = {".txt", ".md", ".pdf"}


class RagError(RuntimeError):
    """User-facing RAG error."""


@dataclass(frozen=True)
class LoadedDocument:
    path: Path
    text: str


@dataclass(frozen=True)
class ChunkRecord:
    id: str
    text: str
    metadata: dict[str, Any]


@dataclass(frozen=True)
class RetrievedChunk:
    text: str
    metadata: dict[str, Any]


def index_paths(
    input_paths: Iterable[str | Path],
    *,
    reset: bool = False,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP,
    collection: Any | None = None,
    openai_client: Any | None = None,
    embed_model: str | None = None,
) -> dict[str, int]:
    require_openai_api_key()
    records = build_chunk_records(input_paths, chunk_size=chunk_size, overlap=overlap)
    if not records:
        raise RagError("No supported text was found. Add .txt, .md, or readable .pdf files.")

    client = openai_client or build_openai_client()
    model = embed_model or os.getenv("RAG_EMBED_MODEL", DEFAULT_EMBED_MODEL)
    embeddings = create_embeddings([record.text for record in records], client, model)
    target_collection = collection or get_chroma_collection(reset=reset)

    target_collection.upsert(
        ids=[record.id for record in records],
        documents=[record.text for record in records],
        metadatas=[record.metadata for record in records],
        embeddings=embeddings,
    )
    file_count = len({record.metadata["source_path"] for record in records})
    return {"files": file_count, "chunks": len(records)}


def answer_question(
    question: str,
    *,
    top_k: int = DEFAULT_TOP_K,
    collection: Any | None = None,
    openai_client: Any | None = None,
    embed_model: str | None = None,
    llm_model: str | None = None,
) -> str:
    if not question.strip():
        raise RagError("Please provide a question.")
    require_openai_api_key()

    client = openai_client or build_openai_client()
    model = embed_model or os.getenv("RAG_EMBED_MODEL", DEFAULT_EMBED_MODEL)
    query_embedding = create_embeddings([question], client, model)[0]
    target_collection = collection or get_chroma_collection(reset=False)
    retrieved = retrieve_chunks(target_collection, query_embedding, top_k=top_k)
    if not retrieved:
        return "资料中没有找到足够依据。请先运行 rag index 建立索引。"

    prompt = build_prompt(question, retrieved)
    response = client.responses.create(
        model=llm_model or os.getenv("RAG_LLM_MODEL", DEFAULT_LLM_MODEL),
        input=prompt,
    )
    return extract_response_text(response)


def build_chunk_records(
    input_paths: Iterable[str | Path],
    *,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP,
) -> list[ChunkRecord]:
    records: list[ChunkRecord] = []
    for file_path in iter_supported_files(input_paths):
        document = load_file(file_path)
        chunks = split_text(document.text, chunk_size=chunk_size, overlap=overlap)
        for chunk_index, chunk in enumerate(chunks):
            metadata = {
                "source_path": str(document.path.resolve()),
                "file_name": document.path.name,
                "chunk_index": chunk_index,
            }
            records.append(
                ChunkRecord(
                    id=make_chunk_id(document.path, chunk_index, chunk),
                    text=chunk,
                    metadata=metadata,
                )
            )
    return records


def iter_supported_files(input_paths: Iterable[str | Path]) -> list[Path]:
    files: list[Path] = []
    for raw_path in input_paths:
        path = Path(raw_path)
        if not path.exists():
            raise RagError(f"Path does not exist: {path}")
        if path.is_dir():
            files.extend(
                child
                for child in sorted(path.rglob("*"))
                if child.is_file() and child.suffix.lower() in SUPPORTED_SUFFIXES
            )
        elif path.suffix.lower() in SUPPORTED_SUFFIXES:
            files.append(path)
    return files


def load_file(path: str | Path, *, pdf_reader_cls: Any | None = None) -> LoadedDocument:
    file_path = Path(path)
    suffix = file_path.suffix.lower()
    if suffix in {".txt", ".md"}:
        text = file_path.read_text(encoding="utf-8", errors="ignore")
    elif suffix == ".pdf":
        text = read_pdf_text(file_path, pdf_reader_cls=pdf_reader_cls)
    else:
        raise RagError(f"Unsupported file type: {file_path}")

    normalized = normalize_text(text)
    if not normalized:
        raise RagError(f"No readable text found in: {file_path}")
    return LoadedDocument(path=file_path, text=normalized)


def read_pdf_text(path: Path, *, pdf_reader_cls: Any | None = None) -> str:
    try:
        reader_cls = pdf_reader_cls or import_pdf_reader()
        reader = reader_cls(str(path))
        page_text = [page.extract_text() or "" for page in reader.pages]
    except RagError:
        raise
    except Exception as exc:
        raise RagError(f"Could not read PDF {path}: {exc}") from exc
    return "\n".join(page_text)


def import_pdf_reader() -> Any:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RagError("pypdf is required to read PDF files. Install project dependencies first.") from exc
    return PdfReader


def split_text(text: str, *, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_OVERLAP) -> list[str]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be greater than or equal to 0 and smaller than chunk_size.")

    normalized = normalize_text(text)
    if not normalized:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))
        chunk = normalized[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(normalized):
            break
        start = end - overlap
    return chunks


def normalize_text(text: str) -> str:
    lines = [line.strip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    return "\n".join(line for line in lines if line).strip()


def make_chunk_id(path: Path, chunk_index: int, text: str) -> str:
    raw = f"{path.resolve()}::{chunk_index}::{text}".encode("utf-8", errors="ignore")
    return hashlib.sha1(raw).hexdigest()


def build_prompt(question: str, chunks: list[RetrievedChunk]) -> str:
    context_lines = []
    for chunk in chunks:
        file_name = chunk.metadata.get("file_name", "unknown")
        chunk_index = chunk.metadata.get("chunk_index", "?")
        context_lines.append(f"[{file_name}#{chunk_index}]\n{chunk.text}")

    context = "\n\n".join(context_lines)
    return f"""你是一个严谨的本地 RAG 问答助手。
请只根据下面的资料片段回答问题。
如果资料中没有找到足够依据，请回答：资料中没有找到足够依据。
每个关键结论后都要用 [file_name#chunk_index] 格式标注来源。
默认使用中文回答，除非用户明确要求其他语言。

资料片段：
{context}

用户问题：
{question.strip()}
"""


def retrieve_chunks(collection: Any, query_embedding: list[float], *, top_k: int) -> list[RetrievedChunk]:
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )
    documents = _first_result_group(results.get("documents"))
    metadatas = _first_result_group(results.get("metadatas"))
    chunks: list[RetrievedChunk] = []
    for document, metadata in zip(documents, metadatas):
        if document:
            chunks.append(RetrievedChunk(text=str(document), metadata=dict(metadata or {})))
    return chunks


def _first_result_group(value: Any) -> list[Any]:
    if not value:
        return []
    if isinstance(value, list) and value and isinstance(value[0], list):
        return value[0]
    if isinstance(value, list):
        return value
    return []


def create_embeddings(texts: list[str], client: Any, model: str) -> list[list[float]]:
    response = client.embeddings.create(model=model, input=texts)
    embeddings: list[list[float]] = []
    for item in response.data:
        embedding = item["embedding"] if isinstance(item, dict) else item.embedding
        embeddings.append(list(embedding))
    return embeddings


def extract_response_text(response: Any) -> str:
    output_text = getattr(response, "output_text", None)
    if output_text:
        return str(output_text).strip()

    output = getattr(response, "output", None)
    if isinstance(output, list):
        text_parts: list[str] = []
        for item in output:
            content = getattr(item, "content", None)
            if isinstance(content, list):
                for part in content:
                    text = getattr(part, "text", None)
                    if text:
                        text_parts.append(str(text))
        if text_parts:
            return "\n".join(text_parts).strip()

    return str(response).strip()


def require_openai_api_key() -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RagError("OPENAI_API_KEY is required for RAG indexing and asking.")
    return api_key


def build_openai_client() -> Any:
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RagError("openai is required for RAG. Install project dependencies first.") from exc
    return OpenAI()


def get_chroma_collection(*, reset: bool = False) -> Any:
    ensure_project_dirs()
    try:
        import chromadb
    except ImportError as exc:
        raise RagError("chromadb is required for RAG. Install project dependencies first.") from exc

    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    if reset:
        try:
            client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass
    return client.get_or_create_collection(name=COLLECTION_NAME, metadata={"hnsw:space": "cosine"})
