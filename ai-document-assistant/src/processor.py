
import re


def clean_text(text):
    """Clean extracted document text."""

    if not isinstance(text, str):
        raise TypeError("Input must be a string.")

    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def split_into_chunks(text, chunk_size=1000, overlap=150):
    """
    Split text into overlapping chunks.

    chunk_size and overlap are measured in characters.
    """

    if not isinstance(text, str):
        raise TypeError("Input must be a string.")

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "Overlap must be non-negative and smaller than chunk size."
        )

    text = clean_text(text)

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        # Avoid splitting words where possible.
        if end < len(text):
            boundary = text.rfind(" ", start, end)

            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - overlap

    return chunks


def get_document_statistics(text):
    """Generate basic document statistics."""

    cleaned = clean_text(text)

    words = cleaned.split()

    return {
        "word_count": len(words),
        "character_count": len(cleaned),
        "line_count": len(cleaned.splitlines()),
        "paragraph_count": len([
            p for p in cleaned.split("\n\n") if p.strip()
        ])
    }
