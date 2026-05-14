from __future__ import annotations

import argparse

from app.ingest import ingest_repository
from app.models import AskRequest, IngestRequest
from app.rag import RAGPipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="klogn terminal UI")
    subcommands = parser.add_subparsers(dest="command", required=True)

    ingest_parser = subcommands.add_parser("ingest")
    ingest_parser.add_argument("repo_path")
    ingest_parser.add_argument("--repo-id", default=None)
    ingest_parser.add_argument("--clone", action="store_true")

    ask_parser = subcommands.add_parser("ask")
    ask_parser.add_argument("question")
    ask_parser.add_argument("--repo-id", default="default")
    ask_parser.add_argument("--top-k", type=int, default=None)

    subcommands.add_parser("desktop", help="Open the standalone desktop assistant window.")

    args = parser.parse_args()

    if args.command == "ingest":
        result = ingest_repository(IngestRequest(repo_path=args.repo_path, repo_id=args.repo_id, clone=args.clone))
        print(f"Indexed repo_id={result['repo_id']} files={result['files_indexed']} chunks={result['chunks_indexed']}")
        if result["bug_report"]:
            print(f"Risk findings: {len(result['bug_report'])}")
        return

    if args.command == "ask":
        request = AskRequest(question=args.question, repo_id=args.repo_id, top_k=args.top_k)
        result = RAGPipeline(request.repo_id).answer(request.question, request.top_k)
        print(result["answer"])
        print("\nCitations:")
        for citation in result["citations"]:
            print(f"- {citation.path}:{citation.start_line}-{citation.end_line} score={citation.score:.3f}")
        return

    if args.command == "desktop":
        from app.desktop import main as run_desktop

        run_desktop()


if __name__ == "__main__":
    main()
