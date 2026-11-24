from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_home():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "AI Contract Compliance Checker API is running"
    }


def test_access_without_token():
    # Attempt to access a protected endpoint without JWT
    response = client.get("/users/me")

    # The API must reject unauthenticated requests
    assert response.status_code == 401

def test_access_with_invalid_token():
    # Send an invalid JWT token
    headers = {
        "Authorization": "Bearer invalid_token_123"
    }

    response = client.get(
        "/users/me",
        headers=headers
    )

    # The API must reject invalid tokens
    assert response.status_code == 401

    # Verify the error message
    assert response.json()["detail"] == "Invalid or expired token"