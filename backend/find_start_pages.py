import pymupdf
import re
from pathlib import Path

folder = Path(__file__).resolve().parent / "legal_sources"

for path in folder.glob("*.pdf"):

    print(f"\nDocument: {path.name}")

    with pymupdf.open(path) as doc:

        for i, page in enumerate(doc):

            text = " ".join(page.get_text().split())

            if re.search(
                r"(?:This Act|This enactment)\s+may be called",
                text,
                re.IGNORECASE
            ):

                print("Suggested start_page:", i + 1)
                print("Preview:", text[:500])

                break

        else:
            print("Starting page not automatically detected.")