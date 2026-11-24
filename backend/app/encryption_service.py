import os
import json

from dotenv import load_dotenv
from cryptography.fernet import Fernet, InvalidToken

load_dotenv()


def get_fernet():
    key = os.getenv("FERNET_KEY")

    if not key:
        raise RuntimeError(
            "FERNET_KEY is missing from environment variables"
        )

    try:
        return Fernet(key.encode())
    except (ValueError, TypeError) as exc:
        raise RuntimeError(
            "FERNET_KEY is invalid"
        ) from exc


def encrypt_text(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    encrypted = get_fernet().encrypt(text.encode("utf-8"))

    return encrypted.decode("utf-8")


def decrypt_text(encrypted_text: str) -> str:
    if not isinstance(encrypted_text, str):
        raise TypeError("Encrypted input must be a string")

    try:
        decrypted = get_fernet().decrypt(
            encrypted_text.encode("utf-8")
        )
    except InvalidToken as exc:
        raise ValueError(
            "Unable to decrypt data: invalid token or key"
        ) from exc

    return decrypted.decode("utf-8")


def encrypt_json(data) -> str:
    serialized = json.dumps(data, ensure_ascii=False)

    return encrypt_text(serialized)


def decrypt_json(encrypted_data: str):
    decrypted = decrypt_text(encrypted_data)

    return json.loads(decrypted)

def read_stored_json(data):
    """
    Read legacy JSON data or Fernet-encrypted JSON.
    """

    if isinstance(data, (dict, list)):
        return data

    if isinstance(data, str):
        return decrypt_json(data)

    raise TypeError("Unsupported stored JSON format")

def encrypt_file_bytes(content: bytes) -> bytes:
    """
    Encrypt PDF or DOCX file content using Fernet.
    """
    if not isinstance(content, bytes):
        raise TypeError("File content must be bytes")

    return get_fernet().encrypt(content)


def decrypt_file_bytes(encrypted_content: bytes) -> bytes:
    """
    Decrypt Fernet-encrypted PDF or DOCX content.
    """
    if not isinstance(encrypted_content, bytes):
        raise TypeError("Encrypted file content must be bytes")

    try:
        return get_fernet().decrypt(encrypted_content)

    except InvalidToken as exc:
        raise ValueError(
            "Unable to decrypt file: invalid token or key"
        ) from exc