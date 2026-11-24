from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app, get_db, get_current_user


@pytest.fixture
def client():
    """
    Create a test client with a simulated authenticated user.

    The mocked database returns no matching analysis
    after applying the ownership filter.
    """

    user_b = SimpleNamespace(id=202)

    mock_db = MagicMock()

    mock_db.query.return_value.join.return_value.filter.return_value.first.return_value = None

    def override_get_db():
        yield mock_db

    def override_get_current_user():
        return user_b

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user

    try:
        with TestClient(app) as test_client:
            yield test_client, mock_db

    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_current_user, None)


def test_reject_unauthorized_json_report(client):
    """
    A user must not access another user's JSON report.
    """

    test_client, mock_db = client

    response = test_client.get("/reports/101")

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Analysis not found"
    }

    mock_db.query.assert_called_once()


def test_reject_unauthorized_pdf_report(client):
    """
    A user must not download another user's PDF report.
    """

    test_client, mock_db = client

    response = test_client.get("/reports/101/pdf")

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Analysis not found"
    }

    mock_db.query.assert_called_once()

@pytest.mark.parametrize(
    "endpoint, expected_action",
    [
        ("/reports/101", "REPORT_VIEWED"),
        ("/reports/101/pdf", "REPORT_DOWNLOADED")
    ]
)
def test_report_audit_logging(
    client,
    monkeypatch,
    endpoint,
    expected_action
):
    from datetime import datetime, timezone
    from app.models import AuditLog

    test_client, mock_db = client

    # Simulate an existing contract
    contract = SimpleNamespace(
        id=10,
        title="Test Contract",
        filename="test_contract.pdf",
        user_id=202
    )

    # Simulate an existing analysis
    analysis = SimpleNamespace(
        id=101,
        contract_id=10,
        analyzed_at=datetime.now(timezone.utc),
        overall_risk="Low",
        clauses={
            "confidentiality": "Test clause"
        },
        verification={
            "confidentiality": "verified"
        },
        findings=[]
    )

    mock_db.query.return_value.join.return_value.filter.return_value.first.return_value = (
        analysis,
        contract
    )

    # Mock PDF generation
    monkeypatch.setattr(
        "app.main.generate_compliance_pdf",
        lambda data: b"%PDF-1.4 test content"
    )

    response = test_client.get(endpoint)

    assert response.status_code == 200

    # Verify audit log creation
    mock_db.add.assert_called_once()

    audit_log = mock_db.add.call_args.args[0]

    assert isinstance(audit_log, AuditLog)
    assert audit_log.user_id == 202
    assert audit_log.contract_id == 10
    assert audit_log.action == expected_action

    mock_db.commit.assert_called_once()