from __future__ import annotations

from personal_agent import cli


def test_cli_rag_index_parses_arguments(monkeypatch, capsys) -> None:
    calls: list[dict[str, object]] = []

    def fake_index_paths(paths, *, reset, chunk_size, overlap):
        calls.append({"paths": paths, "reset": reset, "chunk_size": chunk_size, "overlap": overlap})
        return {"files": 2, "chunks": 5}

    monkeypatch.setattr(cli, "index_paths", fake_index_paths)

    exit_code = cli.main(["rag", "index", "docs", "file.pdf", "--reset", "--chunk-size", "500", "--overlap", "50"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert calls == [{"paths": ["docs", "file.pdf"], "reset": True, "chunk_size": 500, "overlap": 50}]
    assert "Indexed 5 chunks from 2 files." in captured.out


def test_cli_rag_ask_parses_arguments(monkeypatch, capsys) -> None:
    calls: list[dict[str, object]] = []

    def fake_answer_question(question, *, top_k):
        calls.append({"question": question, "top_k": top_k})
        return "answer [doc.md#0]"

    monkeypatch.setattr(cli, "answer_question", fake_answer_question)

    exit_code = cli.main(["rag", "ask", "What is RAG?", "--top-k", "3"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert calls == [{"question": "What is RAG?", "top_k": 3}]
    assert "answer [doc.md#0]" in captured.out


def test_cli_rag_errors_are_user_facing(monkeypatch, capsys) -> None:
    def fake_answer_question(_question, *, top_k):
        raise cli.RagError("OPENAI_API_KEY is required for RAG indexing and asking.")

    monkeypatch.setattr(cli, "answer_question", fake_answer_question)

    exit_code = cli.main(["rag", "ask", "What is RAG?"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "RAG error: OPENAI_API_KEY is required" in captured.err
