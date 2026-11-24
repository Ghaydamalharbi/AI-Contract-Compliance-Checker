from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.main import app
from app.main import get_db
from app.main import get_current_user


def test_user_cannot_access_another_users_analysis():
    """
    Verify that a user cannot access an analysis
    belonging to another user.
    """

    # Simulate authenticated User B
    user_b = SimpleNamespace(id=202)

    # Simulate a database session
    mock_db = MagicMock()

    # The ownership-filtered query must find no matching analysis
    mock_db.query.return_value.join.return_value.filter.return_value.first.return_value = None

    def override_get_db():
        yield mock_db

    def override_get_current_user():
        return user_b

    # Override dependencies without connecting to PostgreSQL
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user

    try:
        with TestClient(app) as client:
            response = client.get("/analyses/101")

        assert response.status_code == 404
        assert response.json() == {
            "detail": "Analysis not found"
        }

        # Confirm that the ownership-filtered query was executed
        mock_db.query.assert_called_once()
        mock_db.query.return_value.join.assert_called_once()
        mock_db.query.return_value.join.return_value.filter.assert_called_once()

    finally:
        # Restore application dependencies after the test
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_current_user, None)