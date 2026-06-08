from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from personal_agent import rag


class FakeEmbeddings:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    def create(self, *, model: str, input: list[str]):
        self.calls.append({"model": model, "input": input})
        return SimpleNamespace(
            data=[SimpleNamespace(embedding=[float(index + 1), float(len(text))]) for index, text in enumerate(input)]
        )


class FakeResponses:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    def create(self, *, model: str, input: str):
        self.calls.append({"model": model, "input": input})
        return SimpleNamespace(output_text="这是一个有来源的回答。[doc.md#0]")


class FakeOpenAI:
    def __init__(self) -> None:
        self.embeddings = FakeEmbeddings()
        self.responses = FakeResponses()


class FakeCollection:
    def __init__(self) -> None:
        self.upserts: list[dict[str, object]] = []
        self.queries: list[dict[str, object]] = []
        self.query_result = {
            "documents": [["RAG lets the model retrieve local context before answering."]],
            "metadatas": [[{"file_name": "doc.md", "chunk_index": 0, "source_path": "/tmp/doc.md"}]],
            "distances": [[0.1]],
        }

    def upsert(self, *, ids, documents, metadatas, embeddings) -> None:
        self.upserts.append(
            {"ids": ids, "documents": documents, "metadatas": metadatas, "embeddings": embeddings}
        )

    def query(self, *, query_embeddings, n_results, include):
        self.queries.append({"query_embeddings": query_embeddings, "n_results": n_results, "include": include})
        return self.query_result


def test_split_text_preserves_overlap_and_skips_empty_chunks() -> None:
    chunks = rag.split_text("abcdefghij", chunk_size=4, overlap=2)

    assert chunks == ["abcd", "cdef", "efgh", "ghij"]
    assert all(chunk for chunk in chunks)


def test_load_text_file_returns_source_metadata(tmp_path: Path) -> None:
    source = tmp_path / "doc.md"
    source.write_text("# Title\n\nRAG notes\n", encoding="utf-8")

    document = rag.load_file(source)

    assert document.path == source
    assert document.text == "# Title\nRAG notes"


def test_pdf_loader_reports_empty_pdf() -> None:
    class EmptyPdfReader:
        def __init__(self, _path: str) -> None:
            self.pages = [SimpleNamespace(extract_text=lambda: "")]

    with pytest.raises(rag.RagError, match="No readable text found"):
        rag.load_file("empty.pdf", pdf_reader_cls=EmptyPdfReader)


def test_pdf_loader_reports_parse_failure() -> None:
    class BrokenPdfReader:
        def __init__(self, _path: str) -> None:
            raise RuntimeError("broken pdf")

    with pytest.raises(rag.RagError, match="Could not read PDF"):
        rag.load_file("broken.pdf", pdf_reader_cls=BrokenPdfReader)


def test_build_prompt_includes_question_chunks_and_citation_rules() -> None:
    prompt = rag.build_prompt(
        "What is RAG?",
        [rag.RetrievedChunk(text="RAG retrieves context.", metadata={"file_name": "doc.md", "chunk_index": 3})],
    )

    assert "What is RAG?" in prompt
    assert "RAG retrieves context." in prompt
    assert "[doc.md#3]" in prompt
    assert "资料中没有找到足够依据" in prompt
    assert "[file_name#chunk_index]" in prompt


def test_index_paths_writes_documents_metadata_and_embeddings(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    source = tmp_path / "doc.txt"
    source.write_text("RAG uses retrieval. " * 20, encoding="utf-8")
    collection = FakeCollection()
    client = FakeOpenAI()

    summary = rag.index_paths(
        [source],
        reset=True,
        chunk_size=60,
        overlap=10,
        collection=collection,
        openai_client=client,
    )

    assert summary["files"] == 1
    assert summary["chunks"] >= 1
    assert len(collection.upserts) == 1
    upsert = collection.upserts[0]
    assert len(upsert["ids"]) == summary["chunks"]
    assert len(upsert["documents"]) == summary["chunks"]
    assert upsert["metadatas"][0]["file_name"] == "doc.txt"
    assert upsert["metadatas"][0]["chunk_index"] == 0
    assert client.embeddings.calls[0]["model"] == rag.DEFAULT_EMBED_MODEL


def test_answer_question_retrieves_context_and_calls_responses(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    collection = FakeCollection()
    client = FakeOpenAI()

    answer = rag.answer_question("What does RAG do?", top_k=2, collection=collection, openai_client=client)

    assert answer == "这是一个有来源的回答。[doc.md#0]"
    assert collection.queries[0]["n_results"] == 2
    assert client.responses.calls[0]["model"] == rag.DEFAULT_LLM_MODEL
    assert "What does RAG do?" in client.responses.calls[0]["input"]
    assert "[doc.md#0]" in client.responses.calls[0]["input"]
