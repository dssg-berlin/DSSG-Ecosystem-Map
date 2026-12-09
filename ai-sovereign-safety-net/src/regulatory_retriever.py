import json
import re
from pathlib import Path
from rank_bm25 import BM25Okapi

BASE_DIR = Path(__file__).resolve().parent.parent
CHUNKS_FILE = BASE_DIR / "data" / "regulatory_chunks.json"


def tokenize(text):
    return re.findall(r"\b\w+\b", text.lower())


class RegulatoryRetriever:

    def __init__(self):
        with open(CHUNKS_FILE, encoding="utf-8") as file:
            self.chunks = json.load(file)

        corpus = [
            tokenize(chunk["text"])
            for chunk in self.chunks
        ]

        self.index = BM25Okapi(corpus)

    def search(
        self,
        query,
        jurisdiction=None,
        source_file=None,
        top_k=3
    ):
        scores = self.index.get_scores(tokenize(query))
        results = []

        for index, chunk in enumerate(self.chunks):

            if jurisdiction and (
                chunk["jurisdiction"] != jurisdiction
            ):
                continue

            if source_file and (
                chunk["source_file"] != source_file
            ):
                continue

            if scores[index] <= 0:
                continue

            result = dict(chunk)
            result["relevance_score"] = round(
                float(scores[index]), 3
            )

            results.append(result)

        results.sort(
            key=lambda item: item["relevance_score"],
            reverse=True
        )

        return results[:top_k]


if __name__ == "__main__":
    retriever = RegulatoryRetriever()

    query = input("Enter regulatory query: ").strip()

    for jurisdiction in ["EU", "India"]:
        print(f"\nJurisdiction: {jurisdiction}")

        results = retriever.search(
            query,
            jurisdiction=jurisdiction,
            top_k=2
        )

        for result in results:
            print("\n" + "=" * 50)
            print("Chunk:", result["chunk_id"])
            print("Source:", result["source_file"])
            print("PDF page:", result["page_number"])
            print("Score:", result["relevance_score"])
            print("\n", result["text"])
