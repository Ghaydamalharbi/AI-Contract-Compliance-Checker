import uuid
from datetime import datetime, timezone
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.main import app, get_db, get_current_user
from app.database import engine
from app.models import User, Contract, ContractAnalysis


def test_database_user_isolation():
    # Verify the actual connected database before writing anything
    with engine.connect() as check_connection:
        database_name = check_connection.execute(
            text("SELECT current_database()")
        ).scalar()

    assert database_name == "contract_compliance_test_db", (
        f"Unsafe test database: {database_name}"
    )

    # Begin a transaction that will be rolled back
    connection = engine.connect()
    transaction = connection.begin()

    db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint"
    )

    try:
        unique_id = uuid.uuid4().hex[:12]

        # Create two temporary users
        user_a = User(
            username=f"test_a_{unique_id}",
            email=f"test_a_{unique_id}@example.com",
            password_hash="test_hash"
        )

        user_b = User(
            username=f"test_b_{unique_id}",
            email=f"test_b_{unique_id}@example.com",
            password_hash="test_hash"
        )

        db.add_all([user_a, user_b])
        db.flush()

        # Create a contract belonging to User A
        contract = Contract(
            title="Authorization Test Contract",
            filename="test_contract.pdf",
            status="uploaded",
            user_id=user_a.id
        )

        db.add(contract)
        db.flush()

        # Create an analysis belonging to User A's contract
        analysis = ContractAnalysis(
            contract_id=contract.id,
            clauses={
                "confidentiality": "Test confidentiality clause"
            },
            verification={
                "confidentiality": "verified"
            },
            overall_risk="Low",
            findings=[]
        )

        db.add(analysis)
        db.flush()

        analysis_id = analysis.id

        def override_get_db():
            yield db

        def override_user_a():
            return user_a

        def override_user_b():
            return user_b

        app.dependency_overrides[get_db] = override_get_db

        with TestClient(app) as client:

            # User A should access their own analysis
            app.dependency_overrides[
                get_current_user
            ] = override_user_a

            response_a = client.get(
                f"/analyses/{analysis_id}"
            )

            assert response_a.status_code == 200
            assert response_a.json()["analysis_id"] == analysis_id

            # User B must not access User A's analysis
            app.dependency_overrides[
                get_current_user
            ] = override_user_b

            response_b = client.get(
                f"/analyses/{analysis_id}"
            )

            assert response_b.status_code == 404
            assert response_b.json()["detail"] == (
                "Analysis not found"
            )

    finally:
        # Restore FastAPI dependencies
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_current_user, None)

        # Close the session and undo all test changes
        db.close()
        transaction.rollback()
        connection.close()

def test_rbac_admin_access():

    with engine.connect() as check_connection:
        database_name = check_connection.execute(
            text("SELECT current_database()")
        ).scalar()

    assert database_name == "contract_compliance_test_db"

    connection = engine.connect()
    transaction = connection.begin()

    db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint"
    )

    try:
        unique_id = uuid.uuid4().hex[:12]

        # Create temporary test accounts
        user = User(
            username=f"user_{unique_id}",
            email=f"user_{unique_id}@example.com",
            password_hash="test_hash",
            role="user"
        )

        admin = User(
            username=f"admin_{unique_id}",
            email=f"admin_{unique_id}@example.com",
            password_hash="test_hash",
            role="admin"
        )

        db.add_all([user, admin])
        db.flush()

        def override_get_db():
            yield db

        app.dependency_overrides[get_db] = override_get_db

        with TestClient(app) as client:

            # Unauthenticated access must be rejected
            response = client.get("/admin/audit-logs")
            assert response.status_code == 401

            # Normal user must be denied
            app.dependency_overrides[get_current_user] = lambda: user

            response = client.get("/admin/audit-logs")

            assert response.status_code == 403
            assert response.json()["detail"] == "Admin access required"

            # Admin must be allowed
            app.dependency_overrides[get_current_user] = lambda: admin

            response = client.get("/admin/audit-logs")

            assert response.status_code == 200

            # Verify administrative audit logging
            assert any(
                log["action"] == "AUDIT_LOGS_VIEWED"
                and log["user_id"] == admin.id
                and log["contract_id"] is None
                for log in response.json()
            )

    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_current_user, None)

        db.close()
        transaction.rollback()
        connection.close()

@pytest.mark.parametrize(
    "endpoint, expected_action, expected_fields",
    [
        (
            "/admin/users",
            "USER_LIST_VIEWED",
            {"id", "username", "email", "role"}
        ),
        (
            "/admin/contracts",
            "CONTRACT_METADATA_VIEWED",
            {
                "contract_id",
                "title",
                "status",
                "user_id",
                "uploaded_at"
            }
        )
    ]
)
def test_admin_metadata_access(
    endpoint,
    expected_action,
    expected_fields
):
    from app.models import AuditLog

    with engine.connect() as check_connection:
        database_name = check_connection.execute(
            text("SELECT current_database()")
        ).scalar()

    assert database_name == "contract_compliance_test_db"

    connection = engine.connect()
    transaction = connection.begin()

    db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint"
    )

    try:
        unique_id = uuid.uuid4().hex[:12]

        user = User(
            username=f"user_{unique_id}",
            email=f"user_{unique_id}@example.com",
            password_hash="test_hash",
            role="user"
        )

        admin = User(
            username=f"admin_{unique_id}",
            email=f"admin_{unique_id}@example.com",
            password_hash="test_hash",
            role="admin"
        )

        db.add_all([user, admin])
        db.flush()

        contract = Contract(
            title="Metadata Test Contract",
            filename="test.pdf",
            status="uploaded",
            user_id=user.id
        )

        db.add(contract)
        db.flush()

        def override_get_db():
            yield db

        app.dependency_overrides[get_db] = override_get_db

        with TestClient(app) as client:

            # Reject unauthenticated access
            response = client.get(endpoint)
            assert response.status_code == 401

            # Reject normal user access
            app.dependency_overrides[get_current_user] = lambda: user

            response = client.get(endpoint)
            assert response.status_code == 403

            # Allow admin access
            app.dependency_overrides[get_current_user] = lambda: admin

            response = client.get(endpoint)
            assert response.status_code == 200

            records = response.json()
            assert len(records) > 0

            # Ensure only permitted fields are returned
            for record in records:
                assert set(record.keys()) == expected_fields

            # Verify administrative audit logging
            audit_log = db.query(AuditLog).filter_by(
                user_id=admin.id,
                action=expected_action
            ).first()

            assert audit_log is not None
            assert audit_log.contract_id is None

    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_current_user, None)

        db.close()
        transaction.rollback()
        connection.close()