import json
from pathlib import Path
import pymupdf

BASE_DIR = Path(__file__).resolve().parent.parent
SOURCE_DIR = BASE_DIR / "regulatory_sources"
OUTPUT_FILE = BASE_DIR / "data" / "regulatory_pages.json"


def extract_regulatory_pages():
    pages = []
    pdf_files = sorted(SOURCE_DIR.rglob("*.pdf"))

    for pdf_path in pdf_files:
        jurisdiction = pdf_path.parent.name
        extracted = 0
        empty = 0

        with pymupdf.open(pdf_path) as document:
            for page_number, page in enumerate(document, start=1):
                text = page.get_text(sort=True).strip()

                if not text:
                    empty += 1
                    continue

                pages.append({
                    "page_id": f"{pdf_path.stem}-p{page_number}",
                    "jurisdiction": jurisdiction,
                    "document": pdf_path.stem,
                    "source_file": str(
                        pdf_path.relative_to(BASE_DIR)
                    ),
                    "page_number": page_number,
                    "text": text
                })

                extracted += 1

            print(
                f"{pdf_path.name}: "
                f"{extracted}/{len(document)} pages extracted, "
                f"{empty} empty pages"
            )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(pages, file, ensure_ascii=False, indent=2)

    print("\nDocuments processed:", len(pdf_files))
    print("Total pages extracted:", len(pages))
    print("Output:", OUTPUT_FILE.name)

    return pages


if __name__ == "__main__":
    extract_regulatory_pages()
