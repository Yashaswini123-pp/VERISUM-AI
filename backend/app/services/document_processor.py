import os
import shutil
from pathlib import Path

from pypdf import PdfReader
from docx import Document
from PIL import Image, ImageOps, UnidentifiedImageError
import pytesseract


# Configure Tesseract OCR on Windows
tesseract_path = os.environ.get(
    "TESSERACT_CMD",
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

if Path(tesseract_path).exists():
    pytesseract.pytesseract.tesseract_cmd = tesseract_path
elif shutil.which("tesseract"):
    pytesseract.pytesseract.tesseract_cmd = shutil.which("tesseract")


def extract_pdf(file_path):
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError("PDF file not found.")

    if path.suffix.lower() != ".pdf":
        raise ValueError("File must be a PDF.")

    reader = PdfReader(str(path))
    text = "\n".join(
        page.extract_text() or "" for page in reader.pages
    ).strip()

    if not text:
        raise ValueError("No readable text found in PDF.")

    return text


def extract_docx(file_path):
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError("DOCX file not found.")

    if path.suffix.lower() != ".docx":
        raise ValueError("File must be a DOCX document.")

    document = Document(str(path))
    text = "\n".join(
        p.text for p in document.paragraphs if p.text.strip()
    ).strip()

    if not text:
        raise ValueError("No readable text found in DOCX.")

    return text


def extract_txt(file_path):
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError("TXT file not found.")

    if path.suffix.lower() != ".txt":
        raise ValueError("File must be a TXT document.")

    text = path.read_text(encoding="utf-8-sig").strip()

    if not text:
        raise ValueError("TXT file is empty.")

    return text


def extract_image(file_path):
    """Extract visible text from an image using Tesseract OCR."""

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError("Image file not found.")

    if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
        raise ValueError("File must be JPG, JPEG, or PNG.")

    try:
        with Image.open(path) as image:
            image = image.convert("RGB")
            text = pytesseract.image_to_string(image).strip()

        if not text:
            raise ValueError(
                "No readable text found in image. Try a clearer image."
            )

        return text

    except UnidentifiedImageError as exc:
        raise ValueError("Unable to read this image file.") from exc
    except pytesseract.TesseractNotFoundError as exc:
        raise RuntimeError(
            "Tesseract OCR is not installed or its path is not configured."
        ) from exc


def extract_image(file_path):
    """Extract visible text from an image using OCR."""

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError("Image file not found.")

    if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
        raise ValueError("Use a JPG, JPEG, or PNG image.")

    try:
        image = Image.open(path)
        text = pytesseract.image_to_string(image).strip()
    except Exception as error:
        raise ValueError(
            "Could not read the image. Please upload a clear image."
        ) from error

    if not text:
        raise ValueError(
            "No readable text found in the image. Try a clearer image."
        )

    return text


def extract_text_from_file(file_path):
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError("File not found.")

    extension = path.suffix.lower()

    if extension == ".pdf":
        return extract_pdf(path)
    elif extension == ".docx":
        return extract_docx(path)
    elif extension == ".txt":
        return extract_txt(path)
    elif extension in {".jpg", ".jpeg", ".png"}:
        return extract_image(path)
    elif extension in {".jpg", ".jpeg", ".png"}:
        return extract_image(path)

    else:
        raise ValueError(
            "Unsupported file type. Use PDF, DOCX, TXT, JPG, JPEG, or PNG."
        )


def extract_text_from_string(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Please enter some text.")

    return text.strip()