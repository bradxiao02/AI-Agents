
from pathlib import Path
import zipfile

import pymupdf
from docx import Document


# ==========================================
# DOCUMENT SECURITY CONFIGURATION
# ==========================================

SUPPORTED_FORMATS = {".pdf", ".docx", ".txt"}

MAX_FILE_SIZE = 20 * 1024 * 1024
MAX_PDF_PAGES = 500
MAX_DOCX_ENTRIES = 2000
MAX_DOCX_UNCOMPRESSED_SIZE = 100 * 1024 * 1024
MAX_DOCX_COMPRESSION_RATIO = 100


# ==========================================
# MAIN DOCUMENT LOADER
# ==========================================

def load_document(file_path):
    """
    Load a document and extract its text.

    Supported formats:
    PDF, DOCX and TXT.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError("Document not found.")

    if not path.is_file():
        raise ValueError("The supplied path is not a file.")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported file format: {extension}"
        )

    file_size = path.stat().st_size

    if file_size == 0:
        raise ValueError("The uploaded file is empty.")

    if file_size > MAX_FILE_SIZE:
        raise ValueError("Document exceeds the 20 MB size limit.")

    if extension == ".pdf":
        text = extract_pdf(path)

    elif extension == ".docx":
        validate_docx_archive(path)
        text = extract_docx(path)

    else:
        text = extract_txt(path)

    cleaned_text = text.strip()

    if not cleaned_text:
        raise ValueError(
            "The document contains no readable text."
        )

    return {
        "filename": path.name,
        "file_type": extension,
        "content": cleaned_text,
        "word_count": len(cleaned_text.split()),
        "character_count": len(cleaned_text)
    }


# ==========================================
# DOCX ARCHIVE VALIDATION
# ==========================================

def validate_docx_archive(path):
    """
    Validate the DOCX ZIP archive before parsing it.

    Protects against malformed archives and basic
    ZIP-bomb-style resource exhaustion.
    """

    try:

        if not zipfile.is_zipfile(path):
            raise ValueError("The uploaded DOCX file is invalid.")

        with zipfile.ZipFile(path, "r") as archive:

            entries = archive.infolist()

            if len(entries) > MAX_DOCX_ENTRIES:
                raise ValueError(
                    "DOCX archive contains too many files."
                )

            total_uncompressed = sum(
                entry.file_size for entry in entries
            )

            if total_uncompressed > MAX_DOCX_UNCOMPRESSED_SIZE:
                raise ValueError(
                    "DOCX archive expands beyond the allowed size."
                )

            for entry in entries:

                if entry.file_size > 0:

                    if entry.compress_size == 0:
                        raise ValueError(
                            "Invalid DOCX compression metadata."
                        )

                    ratio = (
                        entry.file_size / entry.compress_size
                    )

                    if ratio > MAX_DOCX_COMPRESSION_RATIO:
                        raise ValueError(
                            "DOCX archive has a suspicious "
                            "compression ratio."
                        )

                entry_path = Path(entry.filename)

                if entry_path.is_absolute() or ".." in entry_path.parts:
                    raise ValueError(
                        "DOCX archive contains an unsafe file path."
                    )

            required_files = {
                "[Content_Types].xml",
                "word/document.xml"
            }

            archive_files = set(archive.namelist())

            if not required_files.issubset(archive_files):
                raise ValueError(
                    "DOCX archive is missing required components."
                )

    except zipfile.BadZipFile as error:
        raise ValueError(
            "The uploaded DOCX archive is corrupted."
        ) from error


# ==========================================
# PDF EXTRACTION
# ==========================================

def extract_pdf(path):
    """Extract text from a PDF document."""

    text = []

    try:

        with pymupdf.open(path) as pdf:

            if pdf.is_encrypted:
                raise ValueError(
                    "Password-protected PDFs are not supported."
                )

            if pdf.page_count > MAX_PDF_PAGES:
                raise ValueError(
                    "PDF exceeds the 500-page processing limit."
                )

            for page in pdf:
                text.append(page.get_text())

    except ValueError:
        raise

    except Exception as error:
        raise ValueError(
            "Unable to read the PDF. "
            "The file may be corrupted or invalid."
        ) from error

    return "\n".join(text)


# ==========================================
# DOCX EXTRACTION
# ==========================================

def extract_docx(path):
    """Extract text from a Word document."""

    try:

        document = Document(path)

        paragraphs = [
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ]

        # Extract text from tables as well.
        table_text = []

        for table in document.tables:

            for row in table.rows:

                cells = [
                    cell.text.strip()
                    for cell in row.cells
                    if cell.text.strip()
                ]

                if cells:
                    table_text.append(" | ".join(cells))

        return "\n".join(paragraphs + table_text)

    except Exception as error:
        raise ValueError(
            "Unable to read the DOCX document. "
            "The file may be corrupted or invalid."
        ) from error


# ==========================================
# TXT EXTRACTION
# ==========================================

def extract_txt(path):
    """Extract text from a TXT document."""

    try:

        return path.read_text(
            encoding="utf-8",
            errors="replace"
        )

    except OSError as error:
        raise ValueError(
            "Unable to read the text document."
        ) from error
