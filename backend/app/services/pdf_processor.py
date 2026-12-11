
from pypdf import PdfReader


def extract_text_from_pdf(file_path: str) -> str:
    reader = PdfReader(file_path)

    extracted_text = ""

    for page in reader.pages:
        text = page.extract_text()

        if text:
            extracted_text += text + "\n"

    return extracted_text.strip()


def clean_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = " ".join(text.split())

    return text


def split_text_into_chunks(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 200
) -> list:

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size

        chunk = text[start:end]

        if chunk.strip():
            chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


def process_pdf(file_path: str) -> dict:

    text = extract_text_from_pdf(file_path)

    if not text:
        raise ValueError("No readable text found in PDF")

    cleaned_text = clean_text(text)

    chunks = split_text_into_chunks(cleaned_text)

    return {
        "total_characters": len(cleaned_text),
        "total_chunks": len(chunks),
        "chunks": chunks
    }
