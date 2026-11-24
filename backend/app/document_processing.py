from pathlib import Path
from pypdf import PdfReader
from docx import Document
import io
from app.encryption_service import decrypt_file_bytes


def extract_pdf_text(file_path: str | Path) -> str:
    """
    Extract text from a text-based PDF contract.
    Scanned and encrypted PDFs are not supported.
    """

    reader = PdfReader(str(file_path))

    if reader.is_encrypted:
        raise ValueError("Encrypted PDF files are not supported")

    extracted_pages = []

    for page in reader.pages:
        page_text = page.extract_text()

        if page_text:
            extracted_pages.append(page_text)

    extracted_text = "\n".join(extracted_pages).strip()

    if not extracted_text:
        raise ValueError(
            "No extractable text found. Scanned PDFs are not supported."
        )

    return extracted_text

def extract_docx_text(file_path: str | Path) -> str:
    """
    Extract text from a DOCX contract.
    Includes paragraphs and text inside tables.
    """

    document = Document(str(file_path))
    extracted_parts = []

    # Extract paragraphs
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            extracted_parts.append(text)

    # Extract table content
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                text = cell.text.strip()
                if text:
                    extracted_parts.append(text)

    extracted_text = "\n".join(extracted_parts).strip()

    if not extracted_text:
        raise ValueError(
            "No extractable text found in DOCX file."
        )

    return extracted_text

def extract_contract_text(file_path: str | Path) -> str:
    """
    Extract text from encrypted or legacy contract files.

    Encrypted files are decrypted in memory.
    Legacy PDF and DOCX files remain supported.
    """

    file_path = Path(file_path)

    # Detect encrypted files
    if file_path.suffix.lower() == ".enc":
        original_extension = file_path.with_suffix("").suffix.lower()

        # Decrypt file content in memory
        encrypted_content = file_path.read_bytes()
        decrypted_content = decrypt_file_bytes(encrypted_content)

        file_source = io.BytesIO(decrypted_content)

    else:
        original_extension = file_path.suffix.lower()
        file_source = file_path

    # Extract PDF text
    if original_extension == ".pdf":
        reader = PdfReader(file_source)

        if reader.is_encrypted:
            raise ValueError("Password-protected PDFs are not supported")

        extracted_pages = []

        for page in reader.pages:
            page_text = page.extract_text()

            if page_text:
                extracted_pages.append(page_text)

        extracted_text = "\n".join(extracted_pages).strip()

    # Extract DOCX text
    elif original_extension == ".docx":
        document = Document(file_source)
        extracted_parts = []

        for paragraph in document.paragraphs:
            text = paragraph.text.strip()

            if text:
                extracted_parts.append(text)

        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    text = cell.text.strip()

                    if text:
                        extracted_parts.append(text)

        extracted_text = "\n".join(extracted_parts).strip()

    else:
        raise ValueError("Unsupported contract file type")

    if not extracted_text:
        raise ValueError("No extractable text found in contract")

    return extracted_text