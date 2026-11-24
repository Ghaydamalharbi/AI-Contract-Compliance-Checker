# AI Contract Compliance Checker

## 1. Project Overview

The AI Contract Compliance Checker is an intelligent system designed
to automate contract analysis and support compliance risk assessment.

The system combines Large Language Models (LLMs) with a deterministic
rule engine to extract contractual clauses, verify extracted information,
identify potential risks, and generate structured compliance reports.

The backend is implemented using FastAPI and PostgreSQL, with
authentication, role-based access control, encryption, and audit logging
mechanisms to support secure contract processing.

The system supports two roles: User and Admin.

## 2. Key Features

- User registration and authentication using JWT.
- Secure password hashing.
- Role-Based Access Control (RBAC).
- User-level contract ownership verification.
- Contract creation and management.
- PDF and DOCX document upload.
- File validation with a maximum upload size of 10 MB.
- Contract file encryption using Fernet.
- Automatic document text extraction.
- AI-powered contractual clause extraction.
- Verification of extracted clauses against the original text.
- Deterministic compliance risk assessment.
- Encrypted storage of sensitive analysis results.
- Contract analysis history.
- Risk distribution analytics.
- JSON and downloadable PDF reports.
- Automated removal of previous files upon contract re-upload.
- Read-only administrative access to user information.
- Read-only administrative access to contract metadata.
- Administrator-only access to audit logs.
- Audit logging of contract, reporting, and administrative activities.
- Automated functional and security testing.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API development |
| PostgreSQL | Database management |
| SQLAlchemy | Object-relational mapping |
| OpenAI API | AI-powered clause extraction |
| JWT | Authentication |
| bcrypt | Password hashing |
| Fernet | Data and file encryption |
| pypdf | PDF text extraction |
| python-docx | DOCX processing |
| Streamlit | Frontend development |
| Pytest | Automated testing |
| Uvicorn | ASGI application server |
| GitHub | Version control and collaboration |
| GitHub Actions | Planned CI/CD integration |

## 4. System Architecture

The system follows a layered architecture that separates presentation,
application services, business logic, AI processing, and data persistence.

### Architecture Layers

| Layer | Components |
|---|---|
| Presentation Layer | Streamlit frontend |
| Application Layer | FastAPI, authentication, authorization, contract management, analysis orchestration |
| Business Logic and AI Layer | Document processing, LLM integration, clause verification, compliance rules, risk assessment, report generation |
| Data Persistence Layer | PostgreSQL and encrypted document storage |

Audit logging operates as a cross-cutting service across backend
operations.

### Contract Processing Workflow

```text
User / Streamlit Frontend
           |
           v
     FastAPI REST API
           |
           v
Authentication and Authorization
           |
           v
Document Validation and Encryption
           |
           v
Document Text Extraction
           |
           v
OpenAI Clause Extraction
           |
           v
Clause Verification
           |
           v
Deterministic Rule Engine
           |
           v
Risk Assessment
           |
           v
Encrypted Analysis Storage
           |
           v
JSON / PDF Compliance Reports
```

## 5. Project Structure

```text
backend/
├── app/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── security.py
│   ├── document_processing.py
│   ├── encryption_service.py
│   ├── llm_service.py
│   ├── rule_engine.py
│   └── report_service.py
├── tests/
│   ├── conftest.py
│   ├── test_authorization.py
│   ├── test_database_authorization.py
│   ├── test_encrypted_documents.py
│   ├── test_encryption.py
│   ├── test_main.py
│   ├── test_report_authorization.py
│   ├── test_rule_engine.py
│   └── test_upload_security.py
├── uploads/
├── requirements.txt
└── README.md
```

### Module Responsibilities

| Module | Responsibility |
|---|---|
| main.py | API endpoints, authorization, audit logging, and application workflow |
| database.py | Database connection and session management |
| models.py | Database models |
| schemas.py | Request data validation |
| security.py | Authentication, JWT, and password security |
| document_processing.py | Document text extraction |
| encryption_service.py | Data and file encryption and decryption |
| llm_service.py | AI clause extraction and verification |
| rule_engine.py | Compliance rules and risk evaluation |
| report_service.py | PDF report generation |

## 6. Installation and Setup

### Prerequisites

- Python
- PostgreSQL
- OpenAI API key
- pip

### Step 1: Navigate to the Backend Directory

```bash
cd backend
```

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
```

### Step 3: Activate the Virtual Environment

Windows CMD:

```cmd
.venv\Scripts\activate
```

Linux or macOS:

```bash
source .venv/bin/activate
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Configure PostgreSQL

Create two separate PostgreSQL databases:

```sql
CREATE DATABASE contract_compliance_db;
CREATE DATABASE contract_compliance_test_db;
```

The first database is used by the application.

The second database is reserved for automated testing.

### Step 6: Configure Environment Variables

Create a local `.env` file containing the configuration required
by the application, including:

- PostgreSQL database connection settings.
- JWT secret and authentication configuration.
- OpenAI API key.
- Fernet encryption key.

The database connection uses the following environment variables:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=contract_compliance_db
DB_USER=your_database_username
DB_PASSWORD=your_database_password
```

Configure the OpenAI API key and JWT settings according to the
application configuration.

Generate a Fernet encryption key using:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Store the generated key in the `FERNET_KEY` environment variable.

The same encryption key must be retained to decrypt previously
encrypted documents and analysis results.

Never commit environment files, database credentials, API keys,
or encryption keys to version control.

### Step 7: Database Schema Initialization

The application initializes database tables using SQLAlchemy.

For existing databases created before RBAC implementation,
execute the following migration if the role column is missing:

```sql
ALTER TABLE users
ADD COLUMN IF NOT EXISTS role VARCHAR(20)
NOT NULL DEFAULT 'user';
```

Apply this migration separately to the application and test
databases when required.

New databases are initialized using the current database models.

### Step 8: Configure the Administrator Account

All newly registered accounts receive the `user` role by default.

Administrator privileges must be assigned through a trusted
database operation rather than public registration.

Register the intended administrator account first, then execute:

```sql
UPDATE users
SET role = 'admin'
WHERE username = 'systemadmin';
```

Verify the assigned roles:

```sql
SELECT id, username, role
FROM users
ORDER BY id;
```

The project demonstration uses two designated accounts:

| Account | Role |
|---|---|
| user | User |
| systemadmin | Admin |

Account passwords must be configured securely and must not be
included in the repository.

## 7. Running the Backend

Start the FastAPI application:

```bash
python -m uvicorn app.main:app --reload
```

Application address:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

OpenAPI specification:

```text
http://127.0.0.1:8000/openapi.json
```

## 8. API Endpoints

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | /register | Register a new user |
| POST | /login | Authenticate a user |
| GET | /users/me | Retrieve authenticated user information and role |

### Contract Management

| Method | Endpoint | Description |
|---|---|---|
| POST | /contracts | Create a contract record |
| GET | /contracts | Retrieve authenticated user's contracts |
| POST | /contracts/{contract_id}/upload | Upload a contract |
| GET | /contracts/{contract_id}/extract-text | Extract contract text |
| GET | /contracts/{contract_id}/analyze | Analyze a contract |
| GET | /contracts/{contract_id}/analyses | Retrieve analysis history |

### Analysis and Reporting

| Method | Endpoint | Description |
|---|---|---|
| GET | /analyses/{analysis_id} | Retrieve analysis details |
| GET | /reports/{analysis_id} | Retrieve a JSON compliance report |
| GET | /reports/{analysis_id}/pdf | Download a PDF compliance report |
| GET | /analytics/summary | Retrieve user-level risk analytics |

### Administration

| Method | Endpoint | Description |
|---|---|---|
| GET | /admin/users | Retrieve registered user information |
| GET | /admin/contracts | Retrieve contract metadata |
| GET | /admin/audit-logs | Retrieve the latest 100 audit records |

Administrative endpoints require the Admin role.

Protected endpoints require a valid JWT access token.

```text
Authorization: Bearer <access_token>
```

### Common HTTP Status Codes

| Status Code | Description |
|---|---|
| 200 | Successful request |
| 201 | Resource created successfully |
| 400 | Invalid request |
| 401 | Missing, invalid, or expired authentication |
| 403 | Insufficient permissions |
| 404 | Resource not found or inaccessible |
| 422 | Request validation failed |
| 500 | Internal server error |

## 9. Contract Analysis Workflow

1. The user registers and authenticates.
2. The user creates a contract record.
3. The contract document is uploaded and validated.
4. The document is encrypted before being stored.
5. The document is decrypted in memory for text extraction.
6. The AI model extracts relevant contractual clauses.
7. Extracted clauses are verified against the source text.
8. The deterministic rule engine evaluates the extracted clauses.
9. Sensitive analysis results are encrypted and stored.
10. The user retrieves analysis results and compliance reports.
11. Relevant operations are recorded in audit logs.

Contract analysis invokes the OpenAI API and may incur API usage
charges.

Retrieving existing analysis results, generating reports from
stored results, and accessing administrative information do not
require an additional OpenAI API request.

## 10. Supported Contract Clauses

The system supports eight contractual clause categories:

| Clause | Description |
|---|---|
| Confidentiality | Confidential information obligations |
| Termination | Contract termination conditions |
| Payment Terms | Payment obligations and conditions |
| Governing Law | Applicable governing law |
| Data Protection | Personal data protection provisions |
| Penalties | Contractual penalty provisions |
| VAT | Value-added tax provisions |
| SLA | Service level agreement provisions |

## 11. Risk Assessment

The system uses a deterministic rule engine to evaluate contractual
clauses and assign indicative risk levels.

| Risk Level | Description |
|---|---|
| Low | A relevant provision was identified without a risk indicator under the implemented rules |
| Medium | Additional review is required |
| High | A significant risk indicator was detected by the implemented rules |

Each finding includes:

- Rule identifier.
- Clause category.
- Risk level.
- Evaluation status.
- Reason for the finding.
- Supporting textual evidence, when available.

Risk assessment is limited to the implemented compliance rules
and supported clause categories.

The system supports preliminary contract review and does not
replace professional legal assessment.

## 12. Security and Data Protection

The backend implements multiple security controls:

- JWT-based authentication.
- Secure password hashing.
- Role-Based Access Control (RBAC).
- User-level contract ownership verification.
- File extension and content validation.
- File size restrictions.
- Fernet encryption for uploaded contract documents.
- Encryption of extracted clauses and risk findings.
- In-memory document decryption during text extraction.
- Restricted access to administrative endpoints.
- Protection of password hashes in administrative responses.
- Audit logging of relevant user and administrative operations.
- Database transaction rollback during failed operations.

Sensitive configuration values are managed through environment
variables rather than hardcoded credentials.

### 12.1 Role-Based Access Control

The system implements two roles:

#### User

Users can:

- Register and log in.
- Create and upload their own contracts.
- Analyze their own contracts.
- Retrieve their own analysis history.
- View their own compliance reports.
- Download their own PDF reports.
- Access their own risk analytics.

Users cannot access another user's contracts, analysis results,
reports, or administrative endpoints.

#### Admin

Administrators can:

- Log in to the system.
- Retrieve registered user information.
- Retrieve contract metadata.
- Access audit logs.

Administrative access is read-only.

Administrative endpoints do not expose password hashes,
contract document contents, extracted clauses, or analysis findings.

The Admin role does not bypass contract ownership verification
on regular contract and reporting endpoints.

### 12.2 Access Control Matrix

| Functionality | User | Admin |
|---|---|---|
| Authentication | Allowed | Allowed |
| Own contract management | Allowed | Allowed |
| Own contract analysis | Allowed | Allowed |
| Own reports | Allowed | Allowed |
| Other users' contract contents | Denied | Denied |
| Other users' analysis results | Denied | Denied |
| Administrative user list | Denied | Allowed |
| Administrative contract metadata | Denied | Allowed |
| Audit logs | Denied | Allowed |
| Modify user roles through API | Denied | Denied |

### 12.3 Audit Logging

The system records relevant user and administrative activities
in the PostgreSQL database.

| Audit Action | Description |
|---|---|
| CONTRACT_CREATED | A contract record was created |
| CONTRACT_UPLOADED | A contract document was uploaded |
| CONTRACT_ANALYZED | Contract analysis was completed |
| REPORT_VIEWED | A JSON compliance report was accessed |
| REPORT_DOWNLOADED | A PDF report was generated for download |
| AUDIT_LOGS_VIEWED | An administrator accessed audit logs |
| USER_LIST_VIEWED | An administrator accessed user information |
| CONTRACT_METADATA_VIEWED | An administrator accessed contract metadata |

Each audit record contains:

- Audit record ID.
- User ID.
- Contract ID, when applicable.
- Action.
- Timestamp.

Administrative actions that are not associated with a specific
contract have a null contract ID.

## 13. Automated Testing

The backend uses Pytest for automated functional and security
testing.

### 13.1 Test Database Configuration

Create a separate `.env.test` file containing the test database
connection settings.

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=contract_compliance_test_db
DB_USER=your_database_username
DB_PASSWORD=your_database_password
```

The `conftest.py` configuration verifies the test database name
before applying the database settings.

Automated tests must not use the application database.

Database integration tests use transactions and rollback mechanisms
to remove temporary test records.

### 13.2 Running Automated Tests

```bash
python -m pytest tests -v
```

### 13.3 Final Recorded Test Results

```text
27 passed in 3.05s
```

| Metric | Result |
|---|---|
| Total automated tests | 27 |
| Passed | 27 |
| Failed | 0 |
| Pass rate | 100% |
| Execution time | 3.05 seconds |
| Test date | November 24, 2026 |

### 13.4 Test Coverage Areas

| Test Area | Result |
|---|---|
| API availability | Passed |
| Authentication and authorization | Passed |
| Database-level user isolation | Passed |
| Role-Based Access Control | Passed |
| Unauthorized administrative access prevention | Passed |
| Secure file upload | Passed |
| File encryption and decryption | Passed |
| Encrypted document processing | Passed |
| Sensitive data encryption | Passed |
| Compliance rule evaluation | Passed |
| Unauthorized report access prevention | Passed |
| Report access audit logging | Passed |
| PDF download audit logging | Passed |
| Administrative audit logging | Passed |
| Administrative metadata access | Passed |
| Sensitive response field protection | Passed |

The automated report and administrative tests use simulated
data or isolated test database records without invoking the
OpenAI API.

### 13.5 Manual Integration Testing

| Test Scenario | Result |
|---|---|
| User authentication | Passed |
| Contract creation | Passed |
| Encrypted PDF upload | Passed |
| Encrypted DOCX upload | Passed |
| Encrypted PDF text extraction | Passed |
| Encrypted DOCX text extraction | Passed |
| AI-powered contract analysis | Passed |
| Risk assessment | Passed |
| JSON report generation | Passed |
| PDF report generation | Passed |
| Contract re-upload | Passed |
| Previous file removal | Passed |
| User access to another user's analysis | Rejected as expected |
| Unauthenticated administrative access | Rejected as expected |
| User access to audit logs | Rejected as expected |
| Admin access to audit logs | Passed |
| User access to administrative user list | Rejected as expected |
| Admin access to user information | Passed |
| Admin access to contract metadata | Passed |

## 14. Current Limitations

- The system currently supports PDF and DOCX documents.
- Scanned documents without extractable text require additional
  OCR functionality.
- Contract analysis requires access to the OpenAI API.
- AI extraction accuracy depends on document quality and structure.
- Risk assessment is limited to the implemented compliance rules
  and supported clause categories.
- Missing or unverified clauses may require additional review.
- Contract text is transmitted to the configured AI service
  during clause extraction.
- Administrative functionality is limited to read-only access.
- Frontend integration and final system-level validation remain
  separate project activities.

## 15. Future Enhancements

- Optical Character Recognition (OCR).
- Expanded compliance rule coverage.
- Multilingual contract analysis.
- Contract version management.
- Advanced risk analytics.
- Improved document text normalization.
- Enhanced audit log filtering and pagination.
- Automated encryption key rotation.
- Improved monitoring and operational observability.

## 16. Project Status

Backend development has reached the handover stage for the
implemented project scope.

The core contract processing workflow has been successfully
tested, including document encryption, AI extraction, clause
verification, risk assessment, and report generation.

Authentication, Role-Based Access Control, contract ownership
verification, administrative access, and audit logging have
also been implemented and tested.

### Backend Implementation Status

| Component | Status |
|---|---|
| Authentication and JWT | Completed |
| Role-Based Access Control | Completed |
| Contract Management | Completed |
| Document Processing | Completed |
| AI Integration | Completed |
| Compliance Rule Engine | Completed |
| Risk Assessment | Completed |
| Data and File Encryption | Completed |
| JSON and PDF Reporting | Completed |
| Analytics | Completed |
| Audit Logging | Completed |
| Read-Only Administrative Access | Completed |
| Automated Testing | 27/27 Passed |
| Frontend Integration | Next Stage |
| CI/CD Integration | Next Stage |
| Final System-Level Testing | Next Stage |

