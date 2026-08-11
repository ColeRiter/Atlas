from pathlib import Path

from search import FileIndexer, LLMClient


def main() -> None:
    try:
        indexer = FileIndexer()
        print("Building local file index. This may take a few minutes...")
        indexer.refresh([Path.home()])
        print(f"Indexed {len(indexer.entries)} file entries.")

        query = input("Enter your search query: ")
        results = indexer.search(query, top=20)

        api_key = None
        try:
            llm = LLMClient(api_key=api_key)
            reranked = llm.rerank(query, results)
            results = reranked
            print("Results reranked by the LLM.")
        except ValueError as error:
            print("LLM not available:", error)

        for idx, entry in enumerate(results, start=1):
            print(f"{idx}. {entry.name} — {entry.path} [{entry.score:.1f}]")

    except KeyboardInterrupt:
        print("Interrupted.")


if __name__ == "__main__":
    main()
