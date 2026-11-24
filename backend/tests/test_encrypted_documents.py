from io import BytesIO
from docx import Document
from pypdf import PdfWriter

from app.document_processing import extract_contract_text
from app.encryption_service import encrypt_file_bytes


def test_encrypted_pdf_extraction(tmp_path):
    # Create a PDF containing extractable text
    writer = PdfWriter()
    writer.add_blank_page(width=300, height=300)

    # Create an encrypted PDF file
    pdf_buffer = BytesIO()
    writer.write(pdf_buffer)

    original_content = pdf_buffer.getvalue()
    encrypted_content = encrypt_file_bytes(original_content)

    encrypted_path = tmp_path / "contract.pdf.enc"
    encrypted_path.write_bytes(encrypted_content)

    # Verify that the stored content is encrypted
    assert encrypted_path.read_bytes() != original_content

    # A blank PDF has no extractable text
    try:
        extract_contract_text(encrypted_path)
    except ValueError as exc:
        assert "No extractable text" in str(exc)
    else:
        raise AssertionError("Expected an error for a blank PDF")

def test_encrypted_docx_text_extraction(tmp_path):
    # Create a DOCX contract with real text
    document = Document()

    contract_text = (
        "The parties agree to maintain confidentiality "
        "of all sensitive information."
    )

    document.add_paragraph(contract_text)

    # Save DOCX content in memory
    buffer = BytesIO()
    document.save(buffer)

    original_content = buffer.getvalue()

    # Encrypt the contract
    encrypted_content = encrypt_file_bytes(original_content)

    # Save only encrypted bytes
    encrypted_path = tmp_path / "contract.docx.enc"
    encrypted_path.write_bytes(encrypted_content)

    # Verify encryption at rest
    assert encrypted_path.read_bytes() != original_content

    # Extract text through the encrypted document reader
    extracted_text = extract_contract_text(encrypted_path)

    # Verify that the original text is preserved
    assert extracted_text == contract_text