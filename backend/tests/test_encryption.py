import pytest

from app.encryption_service import (
    encrypt_text,
    decrypt_text,
    encrypt_json,
    decrypt_json,
    read_stored_json,
)


def test_text_encryption():
    original = "Confidential Contract"

    encrypted = encrypt_text(original)

    assert encrypted != original
    assert decrypt_text(encrypted) == original


def test_json_encryption():
    original = {
        "confidentiality": "The parties shall protect information.",
        "termination": None,
    }

    encrypted = encrypt_json(original)

    assert isinstance(encrypted, str)
    assert decrypt_json(encrypted) == original


def test_legacy_json_compatibility():
    original = {
        "risk": "Low",
        "status": "Found",
    }

    assert read_stored_json(original) == original


def test_encrypted_json_compatibility():
    original = [
        {
            "rule_id": "CONF-003",
            "risk": "Low",
        }
    ]

    encrypted = encrypt_json(original)

    assert read_stored_json(encrypted) == original


def test_invalid_encrypted_data():
    with pytest.raises(ValueError):
        decrypt_text("invalid-encrypted-data")