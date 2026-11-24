from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app, get_db, get_current_user


@pytest.fixture
def client():
    # Simulate an authenticated user
    user = SimpleNamespace(id=101)

    # Simulate a contract owned by that user
    contract = SimpleNamespace(
        id=10,
        user_id=101,
        status="created",
        filename=""
    )

    mock_db = MagicMock()
    mock_db.query.return_value.filter.return_value.first.return_value = contract

    def override_get_db():
        yield mock_db

    def override_get_current_user():
        return user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_current_user, None)


def test_reject_unsupported_file(client):
    response = client.post(
        "/contracts/10/upload",
        files={
            "file": (
                "malicious.exe",
                b"Fake executable content",
                "application/octet-stream"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Only PDF and DOCX files are allowed"
    )


def test_reject_fake_pdf(client):
    response = client.post(
        "/contracts/10/upload",
        files={
            "file": (
                "fake.pdf",
                b"This is not a real PDF",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid PDF file"


def test_reject_empty_pdf(client):
    response = client.post(
        "/contracts/10/upload",
        files={
            "file": (
                "empty.pdf",
                b"",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Uploaded file is empty"