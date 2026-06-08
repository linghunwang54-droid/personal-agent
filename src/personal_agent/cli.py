from __future__ import annotations

import argparse
import os
import sys

from .local_agent import answer_locally
from .logger import log_event
from .paths import ensure_project_dirs
from .rag import DEFAULT_CHUNK_SIZE, DEFAULT_OVERLAP, DEFAULT_TOP_K, RagError, answer_question, index_paths


def _prefer_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except OSError:
                pass


def main(argv: list[str] | None = None) -> int:
    _prefer_utf8_stdio()
    parser = argparse.ArgumentParser(description="Run the beginner personal assistant agent.")
    parser.add_argument("--local", action="store_true", help="Force no-network local practice mode.")
    parser.add_argument("--once", help="Send one message and exit.")
    subparsers = parser.add_subparsers(dest="command")
    rag_parser = subparsers.add_parser("rag", help="Index local files and ask grounded RAG questions.")
    rag_subparsers = rag_parser.add_subparsers(dest="rag_command", required=True)

    index_parser = rag_subparsers.add_parser("index", help="Index .txt, .md, and .pdf files into ChromaDB.")
    index_parser.add_argument("paths", nargs="+", help="Files or folders to index.")
    index_parser.add_argument("--reset", action="store_true", help="Delete and rebuild the RAG collection first.")
    index_parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    index_parser.add_argument("--overlap", type=int, default=DEFAULT_OVERLAP)

    ask_parser = rag_subparsers.add_parser("ask", help="Ask a question against the indexed local files.")
    ask_parser.add_argument("question", help="Natural-language question to answer.")
    ask_parser.add_argument("--top-k", type=int, default=DEFAULT_TOP_K)
    args = parser.parse_args(argv)

    ensure_project_dirs()
    if args.command == "rag":
        return _run_rag_command(args)

    use_openai = bool(os.getenv("OPENAI_API_KEY")) and not args.local

    if args.once:
        print(_answer(args.once, use_openai))
        return 0

    mode = "OpenAI Agents SDK" if use_openai else "local practice"
    print(f"Personal Agent is running in {mode} mode. Type 'exit' to quit.")
    while True:
        try:
            message = input("你> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if message.lower() in {"exit", "quit", "q"}:
            return 0
        if not message:
            continue
        print(f"Agent> {_answer(message, use_openai)}")


def _answer(message: str, use_openai: bool) -> str:
    if not use_openai:
        return answer_locally(message)

    try:
        from .agent_sdk_app import run_with_agents_sdk

        log_event("user_message", {"message": message, "mode": "openai"})
        answer = run_with_agents_sdk(message)
        log_event("assistant_message", {"message": answer, "mode": "openai"})
        return answer
    except Exception as exc:
        log_event("agent_error", {"message": message, "error": str(exc)})
        return f"OpenAI Agents SDK mode failed: {exc}\nTry running with --local while you fix setup."


def _run_rag_command(args: argparse.Namespace) -> int:
    try:
        if args.rag_command == "index":
            summary = index_paths(
                args.paths,
                reset=args.reset,
                chunk_size=args.chunk_size,
                overlap=args.overlap,
            )
            print(f"Indexed {summary['chunks']} chunks from {summary['files']} files.")
            return 0
        if args.rag_command == "ask":
            print(answer_question(args.question, top_k=args.top_k))
            return 0
    except (RagError, ValueError) as exc:
        print(f"RAG error: {exc}", file=sys.stderr)
        return 1

    print("RAG error: unknown command.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
