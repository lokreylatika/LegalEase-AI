from io import BytesIO
from pathlib import Path

from .config import env, MAX_PAGES, MAX_TEXT


# ==========================================
# 1. IMAGE PREPROCESSING
# ==========================================

def preprocess_image(img):
    import cv2
    import numpy as np
    from PIL import ImageOps

    img = ImageOps.exif_transpose(img).convert("RGB")

    image = np.array(img)

    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)

    height, width = gray.shape

    # Upscale small images without exceeding size limit
    scale = min(
        3.0,
        max(1.0, 1800 / width),
        (25_000_000 / (width * height)) ** 0.5
    )

    if scale > 1:
        gray = cv2.resize(
            gray,
            None,
            fx=scale,
            fy=scale,
            interpolation=cv2.INTER_CUBIC
        )

    # Reduce image noise
    denoised = cv2.fastNlMeansDenoising(
        gray, None, 10, 7, 21
    )

    # Improve text contrast
    processed = cv2.adaptiveThreshold(
        denoised,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11
    )

    return gray, processed


# ==========================================
# 2. OCR WITH CONFIDENCE SCORING
# ==========================================

def ocr(img):
    import pytesseract
    from pytesseract import Output

    cmd = env("TESSERACT_CMD")

    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd

    lang = env("OCR_LANG", "eng")

    gray, processed = preprocess_image(img)

    candidates = []
    errors = []

    # Compare two OCR preprocessing methods
    for image in [gray, processed]:

        try:
            result = pytesseract.image_to_data(
                image,
                lang=lang,
                config="--oem 3 --psm 3",
                output_type=Output.DICT,
                timeout=60
            )

        except RuntimeError as exc:
            errors.append(exc)
            continue

        lines = []
        current_line = []
        previous_line = None

        confidences = []

        for i, word in enumerate(result["text"]):

            word = word.strip()

            if not word:
                continue

            confidence = float(result["conf"][i])

            if confidence >= 0:
                confidences.append(confidence)

            line_key = (
                result["block_num"][i],
                result["par_num"][i],
                result["line_num"][i]
            )

            if line_key != previous_line:

                if current_line:
                    lines.append(" ".join(current_line))

                current_line = []

            current_line.append(word)

            previous_line = line_key

        if current_line:
            lines.append(" ".join(current_line))

        text = "\n".join(lines)

        avg_confidence = (
            sum(confidences) / len(confidences)
            if confidences else 0
        )

        if text.strip():
            candidates.append({
                "text": text,
                "confidence": avg_confidence,
                "length": len(text)
            })

    if not candidates:

        if errors:
            raise errors[-1]

        return ""

    # Balance confidence with text coverage
    max_length = max(c["length"] for c in candidates)

    best = max(
        candidates,
        key=lambda c: (
            0.75 * c["confidence"]
            + 25 * c["length"] / max_length
        )
    )

    print(f"OCR Confidence: {best['confidence']:.2f}%")

    if best["confidence"] < 75:
        print("WARNING: Low OCR confidence. Verify extracted text.")

    return best["text"]


# ==========================================
# 3. DOCUMENT EXTRACTION
# ==========================================

def extract(name, data):

    import pymupdf
    from PIL import Image
    from docx import Document

    ext = Path(name).suffix.lower()

    sections = []

    # --------------------------------------
    # PDF Extraction
    # --------------------------------------

    if ext == ".pdf":

        with pymupdf.open(
            stream=data,
            filetype="pdf"
        ) as doc:

            if doc.is_encrypted:
                raise ValueError(
                    "Encrypted PDFs are unsupported."
                )

            if len(doc) > MAX_PAGES:
                raise ValueError(
                    f"Maximum {MAX_PAGES} PDF pages."
                )

            for i, page in enumerate(doc, 1):

                text = page.get_text().strip()

                # OCR for scanned PDF pages
                if len(text) < 30:

                    if (
                        page.rect.width
                        * page.rect.height
                        * (200 / 72) ** 2
                        > 25_000_000
                    ):
                        raise ValueError(
                            "Scanned page exceeds image size limit."
                        )

                    # Prefer 300 DPI for improved OCR
                    dpi = min(
                        300,
                        int(
                            72 * (
                                25_000_000 /
                                (
                                    page.rect.width
                                    * page.rect.height
                                )
                            ) ** 0.5
                        )
                    )

                    pix = page.get_pixmap(
                        dpi=dpi,
                        alpha=False,
                        colorspace=pymupdf.csRGB
                    )

                    image = Image.frombytes(
                        "RGB",
                        (pix.width, pix.height),
                        pix.samples
                    )

                    text = ocr(image).strip() or text

                sections.append({
                    "location": f"Page {i}",
                    "text": text
                })

    # --------------------------------------
    # DOCX Extraction
    # --------------------------------------

    elif ext == ".docx":

        doc = Document(BytesIO(data))

        paragraphs = [
            p.text
            for p in doc.paragraphs
            if p.text.strip()
        ]

        paragraphs += [
            " | ".join(c.text for c in row.cells)
            for table in doc.tables
            for row in table.rows
        ]

        sections = [
            {
                "location": f"Paragraph group {i // 15 + 1}",
                "text": "\n".join(paragraphs[i:i + 15])
            }
            for i in range(0, len(paragraphs), 15)
        ]

    # --------------------------------------
    # Image Extraction
    # --------------------------------------

    elif ext in {".jpg", ".jpeg", ".png"}:

        with Image.open(BytesIO(data)) as img:

            if img.width * img.height > 25_000_000:
                raise ValueError("Image too large.")

            sections = [
                {
                    "location": "Image 1",
                    "text": ocr(img).strip()
                }
            ]

    else:

        raise ValueError(
            "Use PDF, DOCX, PNG or JPG."
        )

    # --------------------------------------
    # Validation
    # --------------------------------------

    sections = [
        s for s in sections
        if s["text"].strip()
    ]

    if not sections:
        raise ValueError("No readable text found.")

    if sum(
        len(s["text"]) for s in sections
    ) > MAX_TEXT:

        raise ValueError(
            "Document text too long. "
            "Split it into smaller files."
        )

    return sections