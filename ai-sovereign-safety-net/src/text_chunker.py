import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "data" / "regulatory_pages.json"
OUTPUT_FILE = BASE_DIR / "data" / "regulatory_chunks.json"

CHUNK_SIZE = 250
CHUNK_OVERLAP = 50


def create_chunks():
    with open(INPUT_FILE, encoding="utf-8") as file:
        pages = json.load(file)

    chunks = []

    for page in pages:
        words = page["text"].split()
        start = 0
        chunk_number = 1

        while start < len(words):
            end = min(start + CHUNK_SIZE, len(words))
            chunk_text = " ".join(words[start:end])

            chunks.append({
                "chunk_id": (
                    f"{page['page_id']}-c{chunk_number}"
                ),
                "page_id": page["page_id"],
                "jurisdiction": page["jurisdiction"],
                "document": page["document"],
                "source_file": page["source_file"],
                "page_number": page["page_number"],
                "text": chunk_text
            })

            if end == len(words):
                break

            start = end - CHUNK_OVERLAP
            chunk_number += 1

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(chunks, file, ensure_ascii=False, indent=2)

    print("Pages processed:", len(pages))
    print("Chunks created:", len(chunks))
    print("Chunk size:", CHUNK_SIZE, "words")
    print("Overlap:", CHUNK_OVERLAP, "words")
    print("Output:", OUTPUT_FILE.name)

    return chunks


if __name__ == "__main__":
    create_chunks()
